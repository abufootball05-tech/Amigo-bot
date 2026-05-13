"""
Amigo Bot — Keyboards
Reply Keyboard жана Inline Keyboard куруучулар.
Баскычтар Firestore'дон динамикалык жүктөлөт.
"""

from __future__ import annotations

from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from database_handler import get_buttons, get_translation


# ═══════════════════════════════════════════════════════
#  REPLY KEYBOARD  (Туруктуу астыңкы меню)
# ═══════════════════════════════════════════════════════

# Стандарт баскычтар — тил боюнча (Упрощено: 3 кнопки)
MENU_BUTTONS: dict[str, list[list[str]]] = {
    "ky": [
        ["📚 Сабактар", "📙 Менин сабактарым"],
        ["🏆 Рейтинг", "⚙️ Жөндөөлөр"],
    ],
    "ru": [
        ["📚 Уроки", "📙 Мои уроки"],
        ["🏆 Рейтинг", "⚙️ Настройки"],
    ],
    "en": [
        ["📚 Lessons", "📙 My Lessons"],
        ["🏆 Leaderboard", "⚙️ Settings"],
    ],
}


def get_main_menu(lang: str) -> ReplyKeyboardMarkup:
    """Тилге жараша башкы менюну кайтаруу."""
    buttons_layout = MENU_BUTTONS.get(lang, MENU_BUTTONS["ky"])
    keyboard = []
    for row in buttons_layout:
        keyboard.append([KeyboardButton(text=btn) for btn in row])

    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
    )

def get_active_lesson_menu(lang: str) -> ReplyKeyboardMarkup:
    """Сабак учурунда көрүнүүчү төмөнкү меню."""
    labels = {
        "ky": "🛑 Сабакты токтотуу",
        "ru": "🛑 Приостановить урок",
        "en": "🛑 Pause Lesson",
    }
    keyboard = [[KeyboardButton(text=labels.get(lang, "🛑 Stop"))]]
    return ReplyKeyboardMarkup(
        keyboard=keyboard,
        resize_keyboard=True,
        is_persistent=True,
    )


# ═══════════════════════════════════════════════════════
#  LANGUAGE SELECTION & SETTINGS
# ═══════════════════════════════════════════════════════

def get_language_keyboard() -> InlineKeyboardMarkup:
    """Тил тандоо клавиатурасы (Интерфейс үчүн)."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇰🇬 Кыргызча", callback_data="set_lang:ky"),
                InlineKeyboardButton(text="🇷🇺 Русский", callback_data="set_lang:ru"),
                InlineKeyboardButton(text="🇬🇧 English", callback_data="set_lang:en"),
            ]
        ]
    )

def get_settings_keyboard(lang: str) -> InlineKeyboardMarkup:
    """Клавиатура настроек."""
    labels = {
        "ky": {
            "lang": "🌐 Тилди өзгөртүү",
            "pron": "🎙 Айтылышты текшерүү",
        },
        "ru": {
            "lang": "🌐 Сменить язык",
            "pron": "🎙 Проверка произношения",
        },
        "en": {
            "lang": "🌐 Change Language",
            "pron": "🎙 Pronunciation Check",
        }
    }
    l = labels.get(lang, labels["ky"])
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=l["lang"], callback_data="settings_lang")],
            [InlineKeyboardButton(text=l["pron"], callback_data="settings_pron")],
        ]
    )


def get_target_language_keyboard(lang: str) -> InlineKeyboardMarkup:
    """Үйрөнүүчү тилди тандоо клавиатурасы."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="🇰🇬 Кыргыз тили", callback_data="set_target:ky"),
                InlineKeyboardButton(text="🇷🇺 Русский язык", callback_data="set_target:ru"),
                InlineKeyboardButton(text="🇬🇧 English language", callback_data="set_target:en"),
            ]
        ]
    )

def get_proficiency_level_keyboard(target_lang: str, lang: str = "ky") -> InlineKeyboardMarkup:
    """Выбор уровня владения языком — переведённый на язык интерфейса."""
    labels = {
        "ky": {
            "A1": "🟢 Башталгыч (A1)",
            "A2": "🟡 Орто (A2)",
            "B1": "🟠 Жогорку (B1)",
        },
        "ru": {
            "A1": "🟢 Начинающий (A1)",
            "A2": "🟡 Средний (A2)",
            "B1": "🟠 Продвинутый (B1)",
        },
        "en": {
            "A1": "🟢 Beginner (A1)",
            "A2": "🟡 Elementary (A2)",
            "B1": "🟠 Intermediate (B1)",
        },
    }
    l = labels.get(lang, labels["ky"])
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=l["A1"], callback_data=f"set_lvl:{target_lang}:A1")],
            [InlineKeyboardButton(text=l["A2"], callback_data=f"set_lvl:{target_lang}:A2")],
            [InlineKeyboardButton(text=l["B1"], callback_data=f"set_lvl:{target_lang}:B1")],
        ]
    )


# ═══════════════════════════════════════════════════════
#  INTERACTIVE LESSON BUTTONS
# ═══════════════════════════════════════════════════════

def get_lesson_continue_keyboard(lang: str) -> InlineKeyboardMarkup:
    """Кнопка 'Продолжить' для перехода к следующему блоку урока."""
    labels = {
        "ky": "▶️ Улантуу",
        "ru": "▶️ Продолжить",
        "en": "▶️ Continue",
    }
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=labels.get(lang, "▶️ Continue"), callback_data="lesson_next")]
        ]
    )


def get_practice_keyboard(options: list[str]) -> InlineKeyboardMarkup:
    """Клавиатура для ответа на вопрос в процессе урока."""
    buttons = []
    # По 2 кнопки в ряд для компактности
    row = []
    for i, option in enumerate(options):
        row.append(
            InlineKeyboardButton(
                text=option,
                callback_data=f"lesson_ans:{i}",
            )
        )
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
        
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def get_next_lesson_keyboard(lang: str) -> InlineKeyboardMarkup:
    """Кнопка перехода к следующему уроку (после завершения текущего)."""
    labels = {
        "ky": "▶️ Кийинки сабакты баштоо",
        "ru": "▶️ Следующий урок",
        "en": "▶️ Next Lesson",
    }
    return InlineKeyboardMarkup(
        inline_keyboard=[[
            InlineKeyboardButton(
                text=labels.get(lang, "▶️ Next"),
                callback_data="start_lesson"
            )
        ]]
    )


# ═══════════════════════════════════════════════════════
#  DYNAMIC BUTTONS  (Firestore'дон)
# ═══════════════════════════════════════════════════════

async def get_dynamic_inline_keyboard(
    screen: str, lang: str
) -> InlineKeyboardMarkup | None:
    """
    Firestore'доги buttons коллекциясынан
    динамикалык inline клавиатураны куруу.
    """
    buttons_data = await get_buttons(screen, lang)
    if not buttons_data:
        return None

    keyboard = []
    for btn in buttons_data:
        keyboard.append([
            InlineKeyboardButton(
                text=btn["text"],
                callback_data=btn["callback_data"],
            )
        ])
    return InlineKeyboardMarkup(inline_keyboard=keyboard)
