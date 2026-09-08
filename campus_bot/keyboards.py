from telegram import (InlineKeyboardButton,InlineKeyboardMarkup)

def menu_keyboard():

    keyboard = [
        [
            InlineKeyboardButton(
                "📖 Menu",
                callback_data="menu"
            )
        ]

    ]

    return InlineKeyboardMarkup(keyboard)


def back_keyboard():

    keyboard = [
        [

            InlineKeyboardButton(
                "🔙 Back",
                callback_data = "menu"
            )
        ]
    ]

    return InlineKeyboardMarkup(keyboard)


def login_keyboard():

    keyboard = [

        [
            InlineKeyboardButton(
                "🔐 Login",
                callback_data="login"
            )
        ]

    ]

    return InlineKeyboardMarkup(keyboard)

def dashboard_keyboard():

    keyboard = [

        [
            InlineKeyboardButton(
                "👤 Profile",
                callback_data="profile"
            )
        ],

        [
            InlineKeyboardButton(
                "📊 Attendance",
                callback_data="attendance"
            ),

            InlineKeyboardButton(
                "📅 Timetable",
                callback_data="timetable_start"
            )
        ],

        [
            InlineKeyboardButton(
                "📢 Notices",
                callback_data="notices"
            ),

            InlineKeyboardButton(
                "❓ Help",
                callback_data="help"
            )
        ],

        [
            InlineKeyboardButton(
                "🚪 Logout",
                callback_data="logout"
            )
        ]

    ]

    return InlineKeyboardMarkup(keyboard)

from telegram import InlineKeyboardButton, InlineKeyboardMarkup

def sem_keyboard():
    """Step 2 Keyboard: Semester choices (Sem 1 to Sem 8)."""
    keyboard = [
        [
            InlineKeyboardButton("Sem 1", callback_data="tt_sem_1"),
            InlineKeyboardButton("Sem 2", callback_data="tt_sem_2"),
        ],
        [
            InlineKeyboardButton("Sem 3", callback_data="tt_sem_3"),
            InlineKeyboardButton("Sem 4", callback_data="tt_sem_4"),
        ],
        [
            InlineKeyboardButton("Sem 5", callback_data="tt_sem_5"),
            InlineKeyboardButton("Sem 6", callback_data="tt_sem_6"),
        ],
        [
            InlineKeyboardButton("Sem 7", callback_data="tt_sem_7"),
            InlineKeyboardButton("Sem 8", callback_data="tt_sem_8"),
        ],
        [InlineKeyboardButton("🔙 Main Menu", callback_data="menu")]
    ]
    return InlineKeyboardMarkup(keyboard)


def days_keyboard(sem: int):
    """Step 4 Keyboard: Day choices for the chosen semester."""
    days = [
        ("Mon", f"tt_day_{sem}_Monday"),
        ("Tue", f"tt_day_{sem}_Tuesday"),
        ("Wed", f"tt_day_{sem}_Wednesday"),
        ("Thu", f"tt_day_{sem}_Thursday"),
        ("Fri", f"tt_day_{sem}_Friday"),
        ("Sat", f"tt_day_{sem}_Saturday"),
    ]
    
    keyboard = []
    row = []
    for label, callback_code in days:
        row.append(InlineKeyboardButton(label, callback_data=callback_code))
        if len(row) == 3:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)
        
    keyboard.append([InlineKeyboardButton("🔙 Back to Semesters", callback_data="timetable_start")])
    return InlineKeyboardMarkup(keyboard)