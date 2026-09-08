import os
import logging
import django
import asyncio

from dotenv import load_dotenv
from asgiref.sync import sync_to_async

from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)

# --------------------------------------------------
# Environment
# --------------------------------------------------

load_dotenv()

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "campus_bot.settings"
)

django.setup()


# --------------------------------------------------
# Django
# --------------------------------------------------

from django.contrib.auth.models import User

from Gakusei.models import (
    StudentProfile,
    TelegramUser,
    Attendance,
    Notice,
    Timetable,
)


# --------------------------------------------------
# Local imports
# --------------------------------------------------

from keyboards import (
    login_keyboard,
    dashboard_keyboard,
    menu_keyboard,
    back_keyboard,
)

from portal_service import (
    get_portal_profile,
    get_portal_attendance,
    get_portal_notices,
    login_user,
    PortalError,
    PortalLoginError,
    PortalTimeoutError,
    PortalConnectionError,
    PortalHTTPError,
)


# --------------------------------------------------
# Logging
# --------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

logger = logging.getLogger(__name__)


# --------------------------------------------------
# Bot Token
# --------------------------------------------------

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")


# --------------------------------------------------
# Conversation states
# --------------------------------------------------

USERNAME, PASSWORD = range(2)


# ==================================================
# START
# ==================================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    await update.message.reply_text(
        "🎓 Welcome to Campus Buddy\n\n"
        "Use /menu to access your dashboard.",
        reply_markup=menu_keyboard()
    )


# ==================================================
# PROFILE
# ==================================================

async def profile(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):
    query = update.callback_query
    if query:
        await query.answer()

    telegram_id = update.effective_user.id

    # Show a status message while scraping the college portal
    status_text = "🔄 Fetching student profile from college portal..."
    if query:
        await query.edit_message_text(text=status_text)
    else:
        loading_msg = await update.message.reply_text(status_text)

    try:
        # Fetch directly from portal in a non-blocking thread
        prof = await asyncio.to_thread(get_portal_profile, telegram_id)

        message = (
            "👤 *Student Profile*\n\n"
            f"👤 *Name:* {prof['name']}\n"
            f"🆔 *Student ID:* {prof['student_id']}\n"
            f"🔢 *Roll Number:* {prof['roll_number']}\n"
            f"🎓 *Course:* {prof['course']}\n"
            f"🏫 *Branch:* {prof['branch']}\n"
            f"📚 *Semester:* {prof['semester']}\n"
            f"📌 *Section:* {prof['section']}"
        )

        if query:
            await query.edit_message_text(
                text=message,
                parse_mode="Markdown",
                reply_markup=back_keyboard()
            )
        else:
            await loading_msg.edit_text(
                text=message,
                parse_mode="Markdown",
                reply_markup=back_keyboard()
            )

    except PortalLoginError:
        message = (
            "🔐 *Session Expired or Not Logged In*\n\n"
            "Please log in to your college portal using /login."
        )
        if query:
            await query.edit_message_text(
                text=message,
                parse_mode="Markdown",
                reply_markup=login_keyboard()
            )
        else:
            await loading_msg.edit_text(
                text=message,
                parse_mode="Markdown",
                reply_markup=login_keyboard()
            )

    except (PortalTimeoutError, PortalConnectionError, PortalHTTPError):
        message = "❌ Could not connect to the college portal right now. Please try again later."
        if query:
            await query.edit_message_text(text=message, reply_markup=back_keyboard())
        else:
            await loading_msg.edit_text(text=message, reply_markup=back_keyboard())

    except PortalError as exc:
        message = f"❌ Failed to parse profile: {exc}"
        if query:
            await query.edit_message_text(text=message, reply_markup=back_keyboard())
        else:
            await loading_msg.edit_text(text=message, reply_markup=back_keyboard())


# ==================================================
# ATTENDANCE MONTH MENU
# ==================================================

async def attendance(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    keyboard = [
        [
            InlineKeyboardButton(
                "January",
                callback_data="attendance_01"
            ),
            InlineKeyboardButton(
                "February",
                callback_data="attendance_02"
            ),
            InlineKeyboardButton(
                "March",
                callback_data="attendance_03"
            ),
        ],
        [
            InlineKeyboardButton(
                "April",
                callback_data="attendance_04"
            ),
            InlineKeyboardButton(
                "May",
                callback_data="attendance_05"
            ),
            InlineKeyboardButton(
                "June",
                callback_data="attendance_06"
            ),
        ],
        [
            InlineKeyboardButton(
                "July",
                callback_data="attendance_07"
            ),
            InlineKeyboardButton(
                "August",
                callback_data="attendance_08"
            ),
            InlineKeyboardButton(
                "September",
                callback_data="attendance_09"
            ),
        ],
        [
            InlineKeyboardButton(
                "October",
                callback_data="attendance_10"
            ),
            InlineKeyboardButton(
                "November",
                callback_data="attendance_11"
            ),
            InlineKeyboardButton(
                "December",
                callback_data="attendance_12"
            ),
        ],
    ]

    reply_markup = InlineKeyboardMarkup(keyboard)

    query = update.callback_query

    if query:

        await query.edit_message_text(
            "📅 Select attendance month:",
            reply_markup=reply_markup
        )

    else:

        await update.message.reply_text(
            "📅 Select attendance month:",
            reply_markup=reply_markup
        )


# ==================================================
# ATTENDANCE FETCH
# ==================================================

async def attendance_month_callback(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query

    await query.answer()

    telegram_id = update.effective_user.id

    month = query.data.replace(
        "attendance_",
        ""
    )

    try:

        await query.edit_message_text(
            "📊 Fetching attendance..."
        )

        attendance_data = await sync_to_async(
            get_portal_attendance
        )(
            telegram_id,
            month
        )

        if not attendance_data:

            await query.edit_message_text(
                "📊 No attendance data found.",
                reply_markup=back_keyboard()
            )

            return

        message = "📊 *Your Attendance*\n\n"

        for record in attendance_data:

            message += (
                f"📘 *{record['subject_name']}*\n"
                f"Present: {record['present']}\n"
                f"Leave: {record['leave']}\n"
                f"Absent: {record['absent']}\n"
                f"Percentage: {record['percentage']}\n\n"
            )

        await query.edit_message_text(
            message,
            parse_mode="Markdown",
            reply_markup=back_keyboard()
        )

    except PortalLoginError:

        await query.edit_message_text(
            "🔐 Your college portal session has expired.\n\n"
            "Please login again using /login.",
            reply_markup=login_keyboard()
        )

    except PortalTimeoutError:

        await query.edit_message_text(
            "⚠️ Portal request timed out.\n"
            "Please try again."
        )

    except PortalConnectionError:

        await query.edit_message_text(
            "⚠️ Could not connect to the college portal."
        )

    except PortalHTTPError:

        await query.edit_message_text(
            "⚠️ College portal returned an HTTP error."
        )

    except PortalError as error:

        logger.error(
            "Attendance error for Telegram user %s: %s",
            telegram_id,
            error
        )

        await query.edit_message_text(
            "❌ Could not fetch attendance."
        )

    except Exception as error:

        logger.exception(
            "Unexpected attendance error: %s",
            error
        )

        await query.edit_message_text(
            "❌ Something went wrong while fetching attendance."
        )


# ==================================================
# NOTICES
# ==================================================

async def notices(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handler to fetch and display notices."""
    query = update.callback_query
    if query:
        await query.answer()

    telegram_id = update.effective_user.id
    status_text = "📢 Fetching latest notices from college portal..."

    if query:
        await query.edit_message_text(text=status_text)
    else:
        loading_msg = await update.message.reply_text(status_text)

    try:
        # Fetch notices from portal using a background thread
        notice_list = await asyncio.to_thread(get_portal_notices, telegram_id)

        if not notice_list:
            message = "📢 *Notice Board*\n\nNo active notices found on the portal."
        else:
            message = "📢 *Latest College Notices*\n\n"
            for idx, item in enumerate(notice_list, 1):
                message += f"*{idx}. {item['title']}*\n"
                if item["date"] != "N/A":
                    message += f"🗓 _Date: {item['date']}_\n"
                if item["link"]:
                    message += f"🔗 [View Attachment]({item['link']})\n"
                message += "\n"

        if query:
            await query.edit_message_text(
                text=message,
                parse_mode="Markdown",
                disable_web_page_preview=True,
                reply_markup=back_keyboard()
            )
        else:
            await loading_msg.edit_text(
                text=message,
                parse_mode="Markdown",
                disable_web_page_preview=True,
                reply_markup=back_keyboard()
            )

    except PortalLoginError:
        message = "🔐 *Session Expired*\nPlease log in using /login to view notices."
        if query:
            await query.edit_message_text(text=message, parse_mode="Markdown", reply_markup=login_keyboard())
        else:
            await loading_msg.edit_text(text=message, parse_mode="Markdown", reply_markup=login_keyboard())

    except (PortalTimeoutError, PortalConnectionError, PortalHTTPError):
        message = "❌ Could not connect to the college portal right now. Please try again later."
        if query:
            await query.edit_message_text(text=message, reply_markup=back_keyboard())
        else:
            await loading_msg.edit_text(text=message, reply_markup=back_keyboard())

    except PortalError as exc:
        message = f"❌ Failed to parse notices: {exc}"
        if query:
            await query.edit_message_text(text=message, reply_markup=back_keyboard())
        else:
            await loading_msg.edit_text(text=message, reply_markup=back_keyboard())


# ==================================================
# TIMETABLE
# ==================================================

async def timetable(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query

    try:

        telegram_user = await sync_to_async(
            TelegramUser.objects.select_related(
                "student"
            ).get
        )(
            telegram_id=update.effective_user.id
        )

        student = telegram_user.student

        timetable_records = await sync_to_async(list)(
            Timetable.objects.filter(
                semester=student.semester
            ).order_by(
                "day",
                "start_time"
            )
        )

        if not timetable_records:

            message = "📅 No timetable found."

        else:

            message = "📅 *Your Timetable*\n\n"

            current_day = ""

            for record in timetable_records:

                if current_day != record.day:

                    current_day = record.day

                    message += (
                        f"\n📌 *{current_day}*\n"
                    )

                message += (
                    f"{record.start_time.strftime('%H:%M')} - "
                    f"{record.end_time.strftime('%H:%M')} | "
                    f"{record.subject_name}\n"
                )

        if query:

            await query.edit_message_text(
                text=message,
                parse_mode="Markdown",
                reply_markup=back_keyboard()
            )

        else:

            await update.message.reply_text(
                message,
                parse_mode="Markdown",
                reply_markup=back_keyboard()
            )

    except TelegramUser.DoesNotExist:

        message = (
            "🔐 Please login first."
        )

        if query:

            await query.edit_message_text(
                text=message,
                reply_markup=login_keyboard()
            )

        else:

            await update.message.reply_text(
                message,
                reply_markup=login_keyboard()
            )

    except Exception as error:

        logger.exception(
            "Timetable error: %s",
            error
        )

        if query:

            await query.edit_message_text(
                "❌ Could not fetch timetable."
            )

        else:

            await update.message.reply_text(
                "❌ Could not fetch timetable."
            )


# ==================================================
# LOGIN
# ==================================================

async def login(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    if update.callback_query:

        await update.callback_query.answer()

        reply = update.callback_query.message

    else:

        reply = update.message

    await reply.reply_text(
        "🆔 Enter your College ID:"
    )

    return USERNAME


# ==================================================
# GET USERNAME
# ==================================================

async def get_username(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    username = update.message.text.strip()

    if not username:

        await update.message.reply_text(
            "❌ College ID cannot be empty.\n"
            "Please enter your College ID:"
        )

        return USERNAME

    context.user_data["username"] = username

    await update.message.reply_text(
        "🔑 Enter your college portal password:"
    )

    return PASSWORD


# ==================================================
# GET PASSWORD
# ==================================================

async def get_password(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    password = update.message.text

    college_id = context.user_data.get(
        "username"
    )

    if not college_id:

        await update.message.reply_text(
            "❌ College ID missing.\n"
            "Please use /login again."
        )

        return ConversationHandler.END

    try:

        await update.message.reply_text(
            "🔐 Logging into college portal..."
        )

        telegram_id = update.effective_user.id

        # ------------------------------------------
        # Portal Login
        # ------------------------------------------

        await sync_to_async(
            login_user
        )(
            telegram_id,
            college_id,
            password
        )

        # ------------------------------------------
        # Get / create TelegramUser
        # ------------------------------------------

        telegram_user = await sync_to_async(
            TelegramUser.objects.filter(
                telegram_id=telegram_id
            ).first
        )()

        # ------------------------------------------
        # Find student
        # ------------------------------------------

        if telegram_user is None:

            student_profile = await sync_to_async(
                StudentProfile.objects.select_related(
                    "user"
                ).filter(
                    enrollment_no=college_id
                ).first
            )()

            if student_profile:

                await sync_to_async(
                    TelegramUser.objects.create
                )(
                    telegram_id=telegram_id,
                    student=student_profile
                )

                logger.info(
                    "TelegramUser created for %s",
                    telegram_id
                )

            else:

                logger.warning(
                    "StudentProfile not found for %s",
                    college_id
                )

        await update.message.reply_text(
            "✅ Login successful!\n\n"
            "You can now access your college portal data.",
            reply_markup=dashboard_keyboard()
        )

    except PortalTimeoutError:

        await update.message.reply_text(
            "⚠️ Portal login timed out.\n"
            "Please try again."
        )

    except PortalConnectionError:

        await update.message.reply_text(
            "⚠️ Could not connect to the college portal."
        )

    except PortalHTTPError:

        await update.message.reply_text(
            "⚠️ College portal returned an HTTP error."
        )

    except PortalError as error:

        logger.error(
            "Login error for Telegram user %s: %s",
            update.effective_user.id,
            error
        )

        await update.message.reply_text(
            f"❌ Portal login failed:\n{error}"
        )

    except Exception as error:

        logger.exception(
            "Unexpected login error: %s",
            error
        )

        await update.message.reply_text(
            "❌ Something went wrong during login."
        )

    finally:

        context.user_data.pop(
            "username",
            None
        )

        context.user_data.pop(
            "password",
            None
        )

    return ConversationHandler.END


# ==================================================
# LOGOUT
# ==================================================

async def logout(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    if update.callback_query:

        await update.callback_query.answer()

        reply = update.callback_query.message

    else:

        reply = update.message

    telegram_id = update.effective_user.id

    try:

        telegram_user = await sync_to_async(
            TelegramUser.objects.get
        )(
            telegram_id=telegram_id
        )

        await sync_to_async(
            telegram_user.delete
        )()

        await reply.reply_text(
            "✅ Logged out successfully."
        )

    except TelegramUser.DoesNotExist:

        await reply.reply_text(
            "You are not logged in."
        )

    except Exception as error:

        logger.exception(
            "Logout error: %s",
            error
        )

        await reply.reply_text(
            "❌ Could not logout."
        )


# ==================================================
# MENU
# ==================================================

async def menu(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query

    telegram_id = update.effective_user.id

    logged_in = await sync_to_async(
        TelegramUser.objects.filter(
            telegram_id=telegram_id
        ).exists
    )()

    if logged_in:

        message = (
            "🎓 *Campus Buddy Dashboard*"
        )

        if query:

            await query.edit_message_text(
                text=message,
                parse_mode="Markdown",
                reply_markup=dashboard_keyboard()
            )

        else:

            await update.message.reply_text(
                message,
                parse_mode="Markdown",
                reply_markup=dashboard_keyboard()
            )

    else:

        message = (
            "🔐 Please login first."
        )

        if query:

            await query.edit_message_text(
                text=message,
                reply_markup=login_keyboard()
            )

        else:

            await update.message.reply_text(
                message,
                reply_markup=login_keyboard()
            )


# ==================================================
# BACK BUTTON
# ==================================================

async def back(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query

    if query:

        await query.answer()

        await menu(
            update,
            context
        )


# ==================================================
# CALLBACK BUTTON HANDLER
# ==================================================

async def button_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query

    await query.answer()

    if query.data == "menu":

        await menu(
            update,
            context
        )

    elif query.data == "profile":

        await profile(
            update,
            context
        )

    elif query.data == "attendance":

        await attendance(
            update,
            context
        )

    elif query.data == "timetable":

        await timetable(
            update,
            context
        )

    elif query.data == "notices":

        await notices(
            update,
            context
        )

    elif query.data == "back":

        await back(
            update,
            context
        )

    elif query.data == "logout":

        await logout(
            update,
            context
        )


# ==================================================
# LOGIN CONVERSATION HANDLER
# ==================================================

login_handler = ConversationHandler(

    entry_points=[
        CommandHandler(
            "login",
            login
        ),

        CallbackQueryHandler(
            login,
            pattern=r"^login$"
        ),
    ],

    states={

        USERNAME: [

            MessageHandler(
                filters.TEXT & ~filters.COMMAND,
                get_username
            )
        ],

        PASSWORD: [

            MessageHandler(
                filters.TEXT & ~filters.COMMAND,
                get_password
            )
        ],
    },

    fallbacks=[]
)


# ==================================================
# MAIN
# ==================================================

def main():

    if not BOT_TOKEN:

        raise RuntimeError(
            "TELEGRAM_BOT_TOKEN is not configured."
        )

    app = (
        Application
        .builder()
        .token(BOT_TOKEN)
        .build()
    )

    # ----------------------------------------------
    # Commands
    # ----------------------------------------------

    app.add_handler(
        CommandHandler(
            "start",
            start
        )
    )

    app.add_handler(
        CommandHandler(
            "menu",
            menu
        )
    )

    app.add_handler(
        CommandHandler(
            "profile",
            profile
        )
    )

    app.add_handler(
        CommandHandler(
            "attendance",
            attendance
        )
    )

    app.add_handler(
        CommandHandler(
            "notice",
            notices
        )
    )

    app.add_handler(
        CommandHandler(
            "timetable",
            timetable
        )
    )

    app.add_handler(
        CommandHandler(
            "logout",
            logout
        )
    )

    # ----------------------------------------------
    # Login Conversation
    # ----------------------------------------------

    app.add_handler(
        login_handler
    )

    # ----------------------------------------------
    # Attendance month buttons
    # ----------------------------------------------

    app.add_handler(
        CallbackQueryHandler(
            attendance_month_callback,
            pattern=r"^attendance_\d{2}$"
        )
    )


    # ----------------------------------------------
    # Notice button
    # ----------------------------------------------

    app.add_handler(
        CallbackQueryHandler(
            notices, pattern="^notices$"
            )
            )
    # ----------------------------------------------
    # Dashboard buttons
    # ----------------------------------------------

    app.add_handler(
        CallbackQueryHandler(
            button_handler,
            pattern=r"^(menu|profile|attendance|notices|timetable|logout|back)$"
        )
    )

    logger.info(
        "Campus Buddy bot is running..."
    )

    print(
        "Campus Buddy bot is running..."
    )

    app.run_polling()


# ==================================================
# ENTRY POINT
# ==================================================

if __name__ == "__main__":

    main()