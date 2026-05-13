"""
Amigo Bot — Main
Telegram бот для изучения языков с ИИ (aiogram 3.x).
Интерактивные микро-уроки со встроенными вопросами.
"""

from __future__ import annotations

import asyncio
import logging
import re
import sys
import time

from aiogram import Bot, Dispatcher, F, Router, types
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandStart
from aiogram.types import BufferedInputFile, Message, InlineKeyboardMarkup, InlineKeyboardButton

from config import BOT_TOKEN
from database_handler import (
    create_user, get_leaderboard, get_user,
    set_user_language, set_user_target_language, set_user_course_level,
    record_test_attempt, update_course_progress, update_progress,
    get_translation, update_streak, save_learned_words, update_user_info,
    save_active_lesson, get_active_lessons, delete_active_lesson
)
from ai_engine import (
    analyze_speech, chat_with_ai, clear_chat_history,
    generate_lesson, sanitize_for_telegram,
)
from keyboards import (
    get_language_keyboard, get_active_lesson_menu,
    get_main_menu, get_next_lesson_keyboard,
    get_target_language_keyboard, get_proficiency_level_keyboard,
    get_lesson_continue_keyboard, get_practice_keyboard,
    get_settings_keyboard,
)
from curriculum import get_topic_from_curriculum, CURRICULUM

# ──────────────────────────────────────────────
# Утилиты
# ──────────────────────────────────────────────

def anonymize_name(name: str) -> str:
    """Анонимизация имени (Syimykbek -> S***k)."""
    if not name or len(name) < 2:
        return "User***"
    if len(name) <= 3:
        return name[0] + "***"
    return name[0] + "***" + name[-1]

def make_progress_bar(current: int, total: int, length: int = 10) -> str:
    """Рисует красивый прогресс-бар из Unicode символов."""
    filled = min(int(current / max(total, 1) * length), length)
    empty = length - filled
    return "█" * filled + "░" * empty

# ──────────────────────────────────────────────
# Логгинг
# ──────────────────────────────────────────────
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger("amigo")

# ──────────────────────────────────────────────
# Бот и диспетчер
# ──────────────────────────────────────────────
bot = Bot(token=BOT_TOKEN, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()
router = Router(name="main_router")

# Контексты пользователей
# Состояние урока: { "lesson": {blocks...}, "block_idx": 0, "correct": 0, "total_q": 0, "is_custom": False }
_user_state: dict[int, dict] = {}
_user_pronunciation_ctx: dict[int, str] = {}
# Режим ввода кастомной темы: uid -> True
_user_custom_topic_mode: dict[int, bool] = {}
# Выбранный язык для кастомного урока: uid -> "en"/"ru"/"ky"
_user_custom_lang: dict[int, str] = {}
# Состояния генерации
_user_generating: dict[int, bool] = {}

# ═══════════════════════════════════════════════════════
#  /start
# ═══════════════════════════════════════════════════════

@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    uid = message.from_user.id
    user = await get_user(uid)

    if not user:
        user = await create_user(
            uid=uid,
            name=message.from_user.full_name,
            lang="ky",
            username=message.from_user.username or "",
        )
        await message.answer(
            "🎉 <b>Добро пожаловать в Amigo!</b>\n\n"
            "Я — бот для изучения языков с ИИ.\n"
            "Выберите язык интерфейса 👇",
            reply_markup=get_language_keyboard(),
        )
    else:
        # Обновляем имя/username при каждом /start (пользователь мог сменить)
        await update_user_info(uid, message.from_user.full_name, message.from_user.username or "")
        lang = user.get("lang", "ky")
        streak = await update_streak(uid)
        
        level_labels = {"ky": "Деңгээл", "ru": "Уровень", "en": "Level"}
        streak_labels = {"ky": "🔥 Серия", "ru": "🔥 Серия", "en": "🔥 Streak"}
        
        welcome = await get_translation("welcome_back", lang)
        
        await message.answer(
            f"👋 {welcome}, <b>{message.from_user.first_name}</b>!\n\n"
            f"📊 XP: <b>{user.get('xp', 0)}</b> | "
            f"📈 {level_labels.get(lang, 'Level')}: <b>{user.get('level', 1)}</b>\n"
            f"{streak_labels.get(lang, '🔥')}: <b>{streak} дней</b>",
            reply_markup=get_main_menu(lang),
        )


# ═══════════════════════════════════════════════════════
#  НАСТРОЙКИ И ЯЗЫК
# ═══════════════════════════════════════════════════════

@router.message(F.text.in_({"⚙️ Жөндөөлөр", "⚙️ Настройки", "⚙️ Settings"}))
async def handle_settings(message: Message) -> None:
    uid = message.from_user.id
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"
    
    texts = {
        "ky": "⚙️ <b>Жөндөөлөр</b>\nЭмнени өзгөрткүңүз келет?",
        "ru": "⚙️ <b>Настройки</b>\nЧто хотите изменить?",
        "en": "⚙️ <b>Settings</b>\nWhat would you like to change?",
    }
    await message.answer(texts.get(lang, texts["ky"]), reply_markup=get_settings_keyboard(lang))

@router.callback_query(F.data == "settings_lang")
async def cb_settings_lang(callback: types.CallbackQuery) -> None:
    await callback.message.edit_text("🌐 Выберите язык / Choose language:", reply_markup=get_language_keyboard())
    await callback.answer()

@router.callback_query(F.data.startswith("set_lang:"))
async def cb_set_language(callback: types.CallbackQuery) -> None:
    lang = callback.data.split(":")[1]
    uid = callback.from_user.id
    user = await get_user(uid)
    if not user:
        await create_user(uid, callback.from_user.full_name, lang)
    else:
        await set_user_language(uid, lang)
    clear_chat_history(uid)  # Сброс истории чата при смене языка

    confirmations = {
        "ky": "✅ Тил кыргызчага өзгөртүлдү!",
        "ru": "✅ Язык изменён на русский!",
        "en": "✅ Language changed to English!",
    }
    await callback.message.answer(confirmations.get(lang, "✅"), reply_markup=get_main_menu(lang))
    await callback.answer()


# ═══════════════════════════════════════════════════════
#  УРОКИ — Настройка и старт
# ═══════════════════════════════════════════════════════

@router.message(F.text.in_({"📚 Сабактар", "📚 Уроки", "📚 Lessons"}))
async def handle_lessons(message: Message) -> None:
    uid = message.from_user.id
    user = await get_user(uid)
    if not user:
        await message.answer("⚠️ Сначала отправьте /start!")
        return

    lang = user.get("lang", "ky")
    
    texts = {
        "ky": "📚 Кайсы тилди үйрөнгүңүз келет?",
        "ru": "📚 Какой язык хотите изучать?",
        "en": "📚 Which language do you want to learn?",
    }
    custom_btn = {"ky": "✏️ Өз темамды жазуу", "ru": "✏️ Написать свою тему", "en": "✏️ Write my own topic"}
    
    # Keyboard: language selection + custom topic button
    target_kb = get_target_language_keyboard(lang)
    rows = list(target_kb.inline_keyboard)
    rows.append([InlineKeyboardButton(text=custom_btn.get(lang, "✏️"), callback_data="custom_topic")])
    markup = InlineKeyboardMarkup(inline_keyboard=rows)

    await message.answer(texts.get(lang, texts["ky"]), reply_markup=markup)

@router.message(F.text.in_({"📙 Менин сабактарым", "📙 Мои уроки", "📙 My Lessons"}))
async def handle_my_lessons(message: Message) -> None:
    uid = message.from_user.id
    user = await get_user(uid)
    if not user:
        return

    lang = user.get("lang", "ky")
    active_lessons = await get_active_lessons(uid)

    if not active_lessons:
        texts = {"ky": "🤷‍♂️ Белгиленген сабактар жок.\nЖаңы сабак баштоо үчүн «📚 Сабактар» баскычын басыңыз.", "ru": "🤷‍♂️ У вас нет незаконченных уроков.\nНажмите «📚 Уроки» чтобы начать.", "en": "🤷‍♂️ You don't have any unfinished lessons.\nPress «📚 Lessons» to start."}
        await message.answer(texts.get(lang, texts["ru"]))
        return

    texts = {"ky": "📙 <b>Иштелип жаткан сабактар:</b>", "ru": "📙 <b>Ваши незаконченные уроки:</b>", "en": "📙 <b>Your unfinished lessons:</b>"}
    await message.answer(texts.get(lang, texts["ru"]))

    for lesson_id, state in active_lessons.items():
        lesson_data = state.get("lesson", {})
        l_title = lesson_data.get("title", "Lesson")
        b_idx = state.get("block_idx", 0)
        total_b = len(lesson_data.get("blocks", [])) if lesson_data else 0

        res_btn = {"ky": "▶️ Улантуу", "ru": "▶️ Продолжить", "en": "▶️ Continue"}
        del_btn = {"ky": "🗑 Өчүрүү", "ru": "🗑 Удалить", "en": "🗑 Delete"}

        markup = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=res_btn.get(lang, "▶️"), callback_data=f"resumedb:{lesson_id}"),
             InlineKeyboardButton(text=del_btn.get(lang, "🗑"), callback_data=f"deletedb:{lesson_id}")]
        ])
        
        await message.answer(f"📖 <b>{l_title}</b> ({b_idx}/{total_b})", reply_markup=markup)

@router.callback_query(F.data.startswith("resumedb:"))
async def cb_resume_db(callback: types.CallbackQuery) -> None:
    uid = callback.from_user.id
    lesson_id = callback.data.split(":")[1]
    
    active_lessons = await get_active_lessons(uid)
    state = active_lessons.get(lesson_id)
    
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"
    
    if not state:
        await callback.answer("Урок уже завершен" if lang=="ru" else "Lesson finished", show_alert=True)
        await callback.message.delete()
        return
        
    _user_state[uid] = state
    
    await callback.answer()
    await callback.message.answer("🔄", reply_markup=get_active_lesson_menu(lang))
    await _send_current_lesson_block(callback.message, uid, lang)

@router.callback_query(F.data.startswith("deletedb:"))
async def cb_delete_db(callback: types.CallbackQuery) -> None:
    uid = callback.from_user.id
    lesson_id = callback.data.split(":")[1]
    
    await delete_active_lesson(uid, lesson_id)
    
    if uid in _user_state and _user_state[uid].get("id") == lesson_id:
        _user_state.pop(uid, None)
        
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"
    
    await callback.message.edit_text(callback.message.text + ("\n\n🗑 Удален!" if lang=="ru" else "\n\n🗑 Deleted!"), reply_markup=None)
    await callback.answer()

@router.callback_query(F.data == "lesson_new")
async def cb_lesson_new(callback: types.CallbackQuery) -> None:
    uid = callback.from_user.id
    _user_state.pop(uid, None)
    
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"
    
    texts = {
        "ky": "📚 Кайсы тилди үйрөнгүңүз келет?",
        "ru": "📚 Какой язык хотите изучать?",
        "en": "📚 Which language do you want to learn?",
    }
    custom_btn = {"ky": "✏️ Өз темамды жазуу", "ru": "✏️ Написать свою тему", "en": "✏️ Write my own topic"}
    target_kb = get_target_language_keyboard(lang)
    rows = list(target_kb.inline_keyboard)
    rows.append([InlineKeyboardButton(text=custom_btn.get(lang, "✏️"), callback_data="custom_topic")])
    markup = InlineKeyboardMarkup(inline_keyboard=rows)
    await callback.message.edit_text(texts.get(lang, texts["ky"]), reply_markup=markup)
    await callback.answer()


@router.callback_query(F.data == "custom_topic")
async def cb_custom_topic(callback: types.CallbackQuery) -> None:
    """Шаг 1: Спросить на каком языке хочет учиться пользователь."""
    uid = callback.from_user.id
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"

    texts = {
        "ky": "✏️ <b>Жеке сабак</b>\n\nКайсы тилди үйрөнгүңүз келет?",
        "ru": "✏️ <b>Персональный урок</b>\n\nКакой язык вы хотите изучать?",
        "en": "✏️ <b>Custom lesson</b>\n\nWhich language do you want to learn?",
    }
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🇰🇬 Кыргызча", callback_data="custom_topic_lang:ky")],
        [InlineKeyboardButton(text="🇷🇺 Русский язык", callback_data="custom_topic_lang:ru")],
        [InlineKeyboardButton(text="🇬🇧 English", callback_data="custom_topic_lang:en")],
    ])
    await callback.message.edit_text(texts.get(lang, texts["ru"]), reply_markup=markup)
    await callback.answer()


@router.callback_query(F.data.startswith("custom_topic_lang:"))
async def cb_custom_topic_lang(callback: types.CallbackQuery) -> None:
    """Шаг 2: Язык выбран — просим написать тему."""
    uid = callback.from_user.id
    chosen_lang = callback.data.split(":")[1]  # "en", "ru" или "ky"
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"

    _user_custom_lang[uid] = chosen_lang
    _user_custom_topic_mode[uid] = True

    lang_names = {
        "ky": {"ky": "Кыргыз тили", "ru": "Кыргызский", "en": "Kyrgyz"},
        "ru": {"ky": "Орус тили", "ru": "Русский", "en": "Russian"},
        "en": {"ky": "Англис тили", "ru": "Английский", "en": "English"},
    }
    chosen_name = lang_names.get(chosen_lang, {}).get(lang, chosen_lang)

    texts = {
        "ky": (
            f"✏️ <b>Жеке сабак — {chosen_name}</b>\n\n"
            "Кандай тема боюнча сабак алгыңыз келет?\n"
            "Мисалы: <i>Тамак-аш лексикасы</i>, <i>Саякат диалоглору</i>, <i>Саандар 1-100</i>\n\n"
            "Теманы жазыңыз 👇"
        ),
        "ru": (
            f"✏️ <b>Персональный урок — {chosen_name}</b>\n\n"
            "По какой теме вы хотите урок?\n"
            "Например: <i>Лексика еды</i>, <i>Диалоги в путешествии</i>, <i>Числа 1-100</i>\n\n"
            "Напишите тему 👇"
        ),
        "en": (
            f"✏️ <b>Custom lesson — {chosen_name}</b>\n\n"
            "What topic would you like a lesson on?\n"
            "For example: <i>Food vocabulary</i>, <i>Travel dialogues</i>, <i>Numbers 1-100</i>\n\n"
            "Type your topic 👇"
        ),
    }
    await callback.message.edit_text(texts.get(lang, texts["ru"]))
    await callback.answer()

# Удалён старый cb_lesson_resume

@router.callback_query(F.data.startswith("set_target:"))
async def cb_set_target(callback: types.CallbackQuery) -> None:
    target_lang = callback.data.split(":")[1]
    uid = callback.from_user.id
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"

    questions = {"ky": "🎓 Деңгээлиңиз?", "ru": "🎓 Ваш уровень?", "en": "🎓 Your level?"}
    await callback.message.edit_text(
        questions.get(lang, questions["ky"]),
        reply_markup=get_proficiency_level_keyboard(target_lang, lang)
    )
    await callback.answer()

@router.callback_query(F.data.startswith("set_lvl:"))
async def cb_set_level(callback: types.CallbackQuery) -> None:
    parts = callback.data.split(":")
    target_lang, course_level = parts[1], parts[2]
    uid = callback.from_user.id
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"

    await set_user_course_level(uid, target_lang, course_level)
    _user_state.pop(uid, None)

    start_btn = {"ky": "▶️ Баштоо", "ru": "▶️ Начать", "en": "▶️ Start"}
    markup = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text=start_btn.get(lang, "▶️"), callback_data="start_lesson")
    ]])
    
    texts = {
        "ky": f"✅ Деңгээл: {course_level}",
        "ru": f"✅ Уровень: {course_level}",
        "en": f"✅ Level: {course_level}",
    }
    await callback.message.edit_text(texts.get(lang, texts["ky"]), reply_markup=markup)
    await callback.answer()


# ═══════════════════════════════════════════════════════
#  ИНТЕРАКТИВНЫЕ УРОКИ — генерация и доставка
# ═══════════════════════════════════════════════════════

@router.callback_query(F.data == "start_lesson")
async def cb_start_lesson(callback: types.CallbackQuery) -> None:
    uid = callback.from_user.id
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"
    target_lang = user.get("target_lang", "en") if user else "en"

    await update_streak(uid)

    course_level = user.get("course_level", "A1")
    
    # Читаем прогресс для текущего изучаемого языка из progress_by_lang
    progress_by_lang = user.get("progress_by_lang", {})
    lang_progress = progress_by_lang.get(target_lang, {})
    if lang_progress:
        course_level = lang_progress.get("course_level", course_level)
        course_index = lang_progress.get("course_index", 0)
    else:
        course_index = user.get("course_index", 0)
    total_topics = len(CURRICULUM.get(course_level, []))
    topic = get_topic_from_curriculum(course_level, course_index)
    progress_bar = make_progress_bar(course_index, total_topics)

    lesson_word = {"ky": "Сабак", "ru": "Урок", "en": "Lesson"}
    ln = lesson_word.get(lang, "Урок")

    loading = {"ky": "⏳ Жаңы сабак даярдалууда...", "ru": "⏳ Готовлю новый интерактивный урок...", "en": "⏳ Preparing new interactive lesson..."}

    await callback.message.answer(
        f"📊 <b>{course_level}</b> {progress_bar} {course_index}/{total_topics}\n"
        f"📎 {ln} {course_index + 1} — {loading.get(lang, '⏳')}",
        reply_markup=get_active_lesson_menu(lang)
    )
    await callback.answer()

    # Генерация если нет в стейте
    _user_generating[uid] = True
    try:
        lesson = await generate_lesson(topic, lang, target_lang, course_level)
    finally:
        _user_generating.pop(uid, None)

    if not lesson or "blocks" not in lesson:
        err = {"ky": "⚠️ Ката кетти.", "ru": "⚠️ Ошибка генерации.", "en": "⚠️ Generation error."}
        await callback.message.answer(err.get(lang, "⚠️"), reply_markup=get_main_menu(lang))
        return

    lesson_id = f"course_{int(time.time()*1000)}"
    _user_state[uid] = {
        "id": lesson_id,
        "lesson": lesson,
        "block_idx": 0,
        "correct": 0,
        "total_q": len([b for b in lesson["blocks"] if b.get("type") == "practice"]),
    }
    await save_active_lesson(uid, lesson_id, _user_state[uid])
    clear_chat_history(uid)  # Новый урок — чистим историю чата

    title = lesson.get("title", f"{ln} {course_index + 1}")
    await callback.message.answer(f"📚 <b>{title}</b>")
    
    # Отправляем первый блок
    await _send_current_lesson_block(callback.message, uid, lang)

async def _send_current_lesson_block(message, uid: int, lang: str) -> None:
    """Функция отправки текущего блока пользователю."""
    state = _user_state.get(uid)
    if not state or "lesson" not in state:
        return
        
    lesson = state["lesson"]
    b_idx = state["block_idx"]
    blocks = lesson.get("blocks", [])
    
    if b_idx >= len(blocks):
        # Конец урока
        await _finish_lesson(message, uid, lang)
        return
        
    block = blocks[b_idx]
    b_type = block.get("type", "intro")
    
    # Определение иконки
    emojis = {
        "intro": "📖", "vocab": "📝", "practice": "❓",
        "grammar": "📐", "dialogue": "💬", "summary": "🎉"
    }
    emoji = emojis.get(b_type, "📌")
    content = ""
    
    markup = None
    
    if b_type == "practice":
        # Это вопрос — выводим как вопрос
        content = f"{emoji} <b>Практика</b>\n\n{block.get('question', '')}"
        options = block.get('options', [])
        markup = get_practice_keyboard(options)
    else:
        # Это обучающий материал
        content = f"{emoji}\n{block.get('content', '')}"
        markup = get_lesson_continue_keyboard(lang)
        
        # Если это vocab, сохраняем слова (базовая эвристика)
        if b_type == "vocab":
            lines = content.split('\n')
            words = []
            for line in lines:
                if '—' in line:
                    word = line.split('—')[0].strip()
                    if len(word) > 1 and not word.startswith('<'):
                        words.append(word)
            if words:
                await save_learned_words(uid, words)
    
    await message.answer(content, reply_markup=markup)

@router.callback_query(F.data == "lesson_next")
async def cb_lesson_next(callback: types.CallbackQuery) -> None:
    uid = callback.from_user.id
    
    if uid not in _user_state:
        await callback.answer("❌", show_alert=True)
        return
        
    # Удаляем кнопку "Продолжить" у старого сообщения
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass

    _user_state[uid]["block_idx"] += 1
    if "id" in _user_state[uid]:
        await save_active_lesson(uid, _user_state[uid]["id"], _user_state[uid])
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"
    
    await callback.answer()
    await _send_current_lesson_block(callback.message, uid, lang)

@router.callback_query(F.data.startswith("lesson_ans:"))
async def cb_lesson_answer(callback: types.CallbackQuery) -> None:
    uid = callback.from_user.id
    ans_idx = int(callback.data.split(":")[1])
    
    if uid not in _user_state:
        await callback.answer("❌", show_alert=True)
        return
        
    state = _user_state[uid]
    b_idx = state["block_idx"]
    blocks = state["lesson"].get("blocks", [])
    
    if b_idx >= len(blocks):
        return
        
    block = blocks[b_idx]
    if block.get("type") != "practice":
        return
        
    correct_idx = block.get("correct", 0)
    is_correct = (ans_idx == correct_idx)
    explanation = block.get("explanation", "")
    
    if is_correct:
        state["correct"] += 1
        
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"
        
    emoji = "✅" if is_correct else "❌"
    
    # Обновляем сообщение с вопросом, показываем ответ и объяснение
    q_text = block.get("question", "")
    options = block.get("options", [])
    user_ans_text = options[ans_idx] if ans_idx < len(options) else "?"
    correct_text = options[correct_idx] if correct_idx < len(options) else "?"
    
    res_text = (
        f"❓ <b>Практика</b>\n\n<s>{q_text}</s>\n\n"
        f"Вы выбрали: {user_ans_text}\n"
        f"Результат: {emoji} " + ("Правильно!" if is_correct else f"Ошибка. Правильный ответ: {correct_text}") + "\n\n"
        f"💡 <i>{explanation}</i>"
    )
    
    try:
        await callback.message.edit_text(res_text, reply_markup=get_lesson_continue_keyboard(lang))
    except Exception:
        # Если текст слишком длинный или парсинг не прошел
        try:
            await callback.message.edit_reply_markup(reply_markup=None)
            await callback.message.answer(f"{emoji} 💡 <i>{explanation}</i>", reply_markup=get_lesson_continue_keyboard(lang))
        except Exception:
            pass
            
    await callback.answer()


@router.message(F.text.in_({"🛑 Сабакты токтотуу", "🛑 Приостановить урок", "🛑 Pause Lesson"}))
async def handle_pause_lesson(message: Message) -> None:
    uid = message.from_user.id
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"
    
    texts = {
        "ky": "🛑 Сабак токтотулду. Сиз каалаган убакта улантсаңыз болот.",
        "ru": "🛑 Урок приостановлен. Вы можете продолжить в любой момент.",
        "en": "🛑 Lesson paused. You can continue anytime.",
    }
    await message.answer(texts.get(lang, texts["ky"]), reply_markup=get_main_menu(lang))

async def _finish_lesson(message, uid: int, lang: str):
    """Вызывается когда блоки закончились."""
    user = await get_user(uid)
    state = _user_state.get(uid, {})
    
    correct_count = state.get("correct", 0)
    total_q = state.get("total_q", 1)
    if total_q == 0: total_q = 1
    percentage = int((correct_count / total_q) * 100)
    
    await record_test_attempt(uid, passed=(percentage >= 80))
    
    is_custom = state.get("is_custom", False)
    
    if percentage >= 60:
        # Прошел урок
        current_xp = user.get("xp", 0) if user else 0
        xp_earned = 50 + int(percentage / 2)  # Бонус за высокий результат
        
        await update_progress(uid, current_xp + xp_earned)
        
        # Обновляем прогресс (для кастомных просто +1 тема, для основных +1 в индекс)
        await update_course_progress(uid, is_custom)
        
        custom_note = {
            "ky": "\n✏️ <i>Жеке сабак — негизги курска таасир этпейт</i>" if is_custom else "",
            "ru": "\n✏️ <i>Персональный урок — прогресс курса не изменился</i>" if is_custom else "",
            "en": "\n✏️ <i>Custom lesson — course progress unchanged</i>" if is_custom else "",
        }
        texts = {
            "ky": f"🎉 <b>Сабак аяктады!</b>\nСиздин натыйжа: {percentage}% ({correct_count}/{total_q})\n✨ +{xp_earned} XP{custom_note.get(lang, '')}",
            "ru": f"🎉 <b>Урок завершён!</b>\nВаш результат: {percentage}% ({correct_count}/{total_q})\n✨ +{xp_earned} XP{custom_note.get(lang, '')}",
            "en": f"🎉 <b>Lesson complete!</b>\nYour score: {percentage}% ({correct_count}/{total_q})\n✨ +{xp_earned} XP{custom_note.get(lang, '')}",
        }
        await message.answer(texts.get(lang, texts["ru"]), reply_markup=get_main_menu(lang))
        if not is_custom:
            await message.answer("🔜", reply_markup=get_next_lesson_keyboard(lang))
    else:
        # Не прошел - надо повторить
        texts = {
            "ky": f"😢 <b>Сабак аяктады</b>\nСиздин натыйжа: {percentage}%. Кеминде 60% керек. Бул сабакты кайра өтүңүз.",
            "ru": f"😢 <b>Урок завершён</b>\nВаш результат: {percentage}%. Нужно минимум 60%. Повторите этот урок.",
            "en": f"😢 <b>Lesson finished</b>\nYour score: {percentage}%. You need at least 60%. Try again.",
        }
        retry_btn = {"ky": "🔄 Кайра", "ru": "🔄 Повторить", "en": "🔄 Retry"}
        markup = InlineKeyboardMarkup(inline_keyboard=[[
            InlineKeyboardButton(text=retry_btn.get(lang, "🔄"), callback_data="start_lesson")
        ]])
        await message.answer(texts.get(lang, texts["ru"]), reply_markup=get_main_menu(lang))
        await message.answer("🔄", reply_markup=markup)

    if "id" in state:
        await delete_active_lesson(uid, state["id"])
    _user_state.pop(uid, None)


# ═══════════════════════════════════════════════════════
#  ПРОИЗНОШЕНИЕ
# ═══════════════════════════════════════════════════════

@router.callback_query(F.data == "settings_pron")
async def cb_settings_pron(callback: types.CallbackQuery) -> None:
    uid = callback.from_user.id
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"

    texts = {
        "ky": "🎙 <b>Айтылышты текшерүү</b>\nАлгач текстти жазыңыз, андан кийин үн жиберинизе.",
        "ru": "🎙 <b>Проверка произношения</b>\nСначала напишите текст, затем отправьте голосовое.",
        "en": "🎙 <b>Pronunciation Check</b>\nFirst type the text, then send a voice message.",
    }
    _user_pronunciation_ctx[uid] = ""
    await callback.message.answer(texts.get(lang, texts["ru"]))
    await callback.answer()


@router.message(F.voice)
async def handle_voice(message: Message) -> None:
    uid = message.from_user.id
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"

    expected = _user_pronunciation_ctx.get(uid, "")
    if not expected:
        texts = {"ky": "⚠️ Алгач текст жазыңыз!", "ru": "⚠️ Сначала напишите текст!", "en": "⚠️ Type text first!"}
        await message.answer(texts.get(lang, texts["ru"]))
        return

    analyzing = {"ky": "🔍 Анализденүүдө...", "ru": "🔍 Анализирую...", "en": "🔍 Analyzing..."}
    await message.answer(analyzing.get(lang, "🔍"))

    voice_file = await bot.get_file(message.voice.file_id)
    voice_data = await bot.download_file(voice_file.file_path)
    audio_bytes = voice_data.read()

    result = await analyze_speech(audio_bytes, expected, lang)

    score = result.get("accuracy_score", 0)
    grades = {
        "ru": ["🌟 Отлично!", "👍 Хорошо!", "😐 Удовлетворительно", "💪 Нужно практиковаться"],
        "ky": ["🌟 Мыкты!", "👍 Жакшы!", "😐 Канааттандырарлык", "💪 Машыгуу керек"],
        "en": ["🌟 Excellent!", "👍 Good!", "😐 OK", "💪 Keep practicing"],
    }
    g = grades.get(lang, grades["ru"])
    grade = g[0] if score >= 90 else g[1] if score >= 70 else g[2] if score >= 50 else g[3]

    response = (
        f"🎙 <b>{score}/100</b> {grade}\n\n"
        f"📝 {result.get('recognized_text', '—')}\n"
        f"💡 {result.get('pronunciation_notes', '')}\n"
        f"📋 {result.get('overall_feedback', '')}"
    )

    xp_earned = score // 10
    if user:
        await update_progress(uid, user.get("xp", 0) + xp_earned)
        response += f"\n\n✨ +{xp_earned} XP"

    response = sanitize_for_telegram(response)
    await message.answer(response[:4000])
    _user_pronunciation_ctx.pop(uid, None)


# ═══════════════════════════════════════════════════════
#  РЕЙТИНГ
# ═══════════════════════════════════════════════════════

@router.message(F.text.in_({"🏆 Рейтинг", "🏆 Leaderboard"}))
async def handle_leaderboard(message: Message) -> None:
    uid = message.from_user.id
    user = await get_user(uid)
    lang = user.get("lang", "ky") if user else "ky"

    leaders = await get_leaderboard(10)

    headers = {
        "ky": "🏆 <b>Рейтинг — Мыкты 10</b>\n",
        "ru": "🏆 <b>Рейтинг — Топ 10</b>\n",
        "en": "🏆 <b>Leaderboard — Top 10</b>\n",
    }
    text = headers.get(lang, headers["ru"])
    medals = ["🥇", "🥈", "🥉"]

    for i, leader in enumerate(leaders):
        medal = medals[i] if i < 3 else f"{i + 1}."
        leader_uid = leader.get("uid", 0)
        name = leader.get("name", "?")
        tg_username = leader.get("username", "")
        xp = leader.get("xp", 0)
        streak = leader.get("streak_days", 0)
        topics = leader.get("topics_passed", 0)
        taken = leader.get("tests_taken", 0)
        passed = leader.get("tests_passed", 0)
        pct = int(passed / taken * 100) if taken > 0 else 0

        created_at_str = leader.get("created_at")
        if created_at_str:
            try:
                import datetime
                created_dt = datetime.datetime.fromisoformat(created_at_str.replace("Z", "+00:00"))
                days_on_bot = str(max(1, (datetime.datetime.now(datetime.timezone.utc) - created_dt).days))
            except Exception:
                days_on_bot = "?"
        else:
            days_on_bot = "?"

        # Формируем отображаемое имя с ссылкой
        if tg_username:
            # @username — кликабельная ссылка
            display = f'<a href="https://t.me/{tg_username}">{name}</a> (@{tg_username})'
        else:
            # Анонимный пользователь — ссылка по uid
            anon = anonymize_name(name)
            display = f'<a href="tg://user?id={leader_uid}">{anon}</a>'

        me = " ← 👤" if leader_uid == uid else ""

        # Прогресс по всем языкам
        prog_by_lang = leader.get("progress_by_lang", {})
        lang_lines = []
        lang_icons = {"en": "🇬🇧", "ru": "🇷🇺", "ky": "🇰🇬"}
        for tl, prog in prog_by_lang.items():
            if isinstance(prog, dict) and prog.get("course_index", 0) > 0:
                icon = lang_icons.get(tl, "📖")
                lang_lines.append(f"{icon} {prog.get('course_level','A1')} — {prog.get('course_index',0)} тем")
        lang_str = " | ".join(lang_lines)
        if lang_str and topics > 0:
            progress_str = f"📚 {topics} тем ({lang_str})"
        elif topics > 0:
            progress_str = f"📚 {topics} тем"
        else:
            progress_str = "📚 0 тем"

        text += (
            f"\n━━━━━━━━━━━━━━━━━━\n"
            f"{medal} {display}{me}\n"
            f"📊 {xp} XP | 🔥 {streak} дн. | ⏳ {days_on_bot} дн.\n"
            f"{progress_str} | ✅ {pct}%\n"
        )
    text += "━━━━━━━━━━━━━━━━━━"

    await message.answer(text, disable_web_page_preview=True)


# ═══════════════════════════════════════════════════════
#  СВОБОДНЫЙ ЧАТ
# ═══════════════════════════════════════════════════════

@router.message(F.text)
async def handle_text(message: Message) -> None:
    uid = message.from_user.id
    user = await get_user(uid)

    if not user:
        await message.answer("⚠️ Сначала отправьте /start!")
        return

    lang = user.get("lang", "ky")

    if _user_generating.get(uid):
        texts = {
            "ky": "⏳ Сураныч, күтө туруңуз. Мен сизге сабак даярдап жатам...",
            "ru": "⏳ Пожалуйста, подождите. Я готовлю для вас урок...",
            "en": "⏳ Please wait. I am preparing your lesson...",
        }
        await message.answer(texts.get(lang, texts["ru"]))
        return

    # Произношение — сохраняем текст
    if uid in _user_pronunciation_ctx and _user_pronunciation_ctx[uid] == "":
        _user_pronunciation_ctx[uid] = message.text
        texts = {
            "ky": f"✅ Текст кабыл алынды: <i>{message.text}</i>\n\nҮн жиберинизе 🎙",
            "ru": f"✅ Текст принят: <i>{message.text}</i>\n\nОтправьте голосовое 🎙",
            "en": f"✅ Text received: <i>{message.text}</i>\n\nSend voice message 🎙",
        }
        await message.answer(texts.get(lang, texts["ru"]))
        return

    # Кастомная тема — пользователь вводит тему для персонального урока
    if _user_custom_topic_mode.get(uid):
        _user_custom_topic_mode.pop(uid, None)
        custom_topic = message.text.strip()

        if len(custom_topic) < 3:
            err = {"ky": "⚠️ Тема өтө кыска. Кайра жазыңыз.", "ru": "⚠️ Тема слишком короткая. Попробуйте ещё раз.", "en": "⚠️ Topic too short. Please try again."}
            await message.answer(err.get(lang, err["ru"]))
            _user_custom_topic_mode[uid] = True  # оставляем в режиме ввода
            return

        # Берём язык из двухшагового выбора; если вдруг нет — берём target_lang профиля
        target_lang = _user_custom_lang.pop(uid, None) or user.get("target_lang", "en")
        course_level = user.get("course_level", "A1") if user else "A1"

        lang_names = {
            "ky": {"ky": "Кыргыз тили", "ru": "Кыргызский", "en": "Kyrgyz"},
            "ru": {"ky": "Орус тили", "ru": "Русский", "en": "Russian"},
            "en": {"ky": "Англис тили", "ru": "Английский", "en": "English"},
        }
        tl_name = lang_names.get(target_lang, {}).get(lang, target_lang)

        info = {
            "ky": f"✏️ <b>Жеке сабак: \"{custom_topic}\"</b>\n🌐 Тил: {tl_name}\n⏳ Даярдалууда...",
            "ru": f"✏️ <b>Персональный урок: \"{custom_topic}\"</b>\n🌐 Язык: {tl_name}\n⏳ Готовлю урок...",
            "en": f"✏️ <b>Custom lesson: \"{custom_topic}\"</b>\n🌐 Language: {tl_name}\n⏳ Preparing...",
        }
        await message.answer(info.get(lang, info["ru"]), reply_markup=get_active_lesson_menu(lang))

        # ПРАВИЛЬНАЯ ЛОГИКА:
        # lang       = язык профиля пользователя (на нём будут объяснения)
        # target_lang = язык который хочет УЧИТЬ пользователь (выбрал сам)
        # Пример: интерфейс Русский, учит Английский → объяснения на русском, учим английские слова
        _user_generating[uid] = True
        try:
            lesson = await generate_lesson(custom_topic, lang, target_lang, course_level)
        finally:
            _user_generating.pop(uid, None)

        if not lesson or "blocks" not in lesson:
            err = {"ky": "⚠️ Ката кетти. Кайра аракет кылыңыз.", "ru": "⚠️ Ошибка. Попробуйте позже.", "en": "⚠️ Error. Try again later."}
            await message.answer(err.get(lang, err["ru"]), reply_markup=get_main_menu(lang))
            return

        lesson_id = f"custom_{int(time.time()*1000)}"
        # is_custom=True — прогресс курса НЕ продвигается по окончании
        _user_state[uid] = {
            "id": lesson_id,
            "lesson": lesson,
            "block_idx": 0,
            "correct": 0,
            "total_q": len([b for b in lesson["blocks"] if b.get("type") == "practice"]),
            "is_custom": True,
        }
        await save_active_lesson(uid, lesson_id, _user_state[uid])

        title = lesson.get("title", custom_topic)
        await message.answer(f"✏️ <b>{title}</b>")
        # UI кнопки (Продолжить, Правильно и т.д.) — на языке интерфейса пользователя
        await _send_current_lesson_block(message, uid, lang)
        return



    # ИИ чат
    # Передаем текущий блок из урока как контекст (если есть)
    context = ""
    if uid in _user_state and "lesson" in _user_state[uid]:
        state = _user_state[uid]
        b_idx = state.get("block_idx", 0)
        blocks = state["lesson"].get("blocks", [])
        if b_idx < len(blocks):
            context = str(blocks[b_idx])

    thinking = {"ky": "🤔 Ойлонууда...", "ru": "🤔 Думаю...", "en": "🤔 Thinking..."}
    await message.answer(thinking.get(lang, "🤔"))

    response = await chat_with_ai(message.text, lang, context, uid=uid)
    response = sanitize_for_telegram(response)
    
    # Безопасное разбиение текста (до 4000 символов, стараемся по абзацам)
    if len(response) <= 4000:
        await message.answer(response)
    else:
        # Убираем HTML при разбиении, чтобы не сломать парсер
        safe_response = re.sub(r'<[^>]+>', '', response)
        for i in range(0, len(safe_response), 4000):
            await message.answer(safe_response[i:i+4000])


# ═══════════════════════════════════════════════════════
#  ЗАПУСК
# ═══════════════════════════════════════════════════════

async def main() -> None:
    logger.info("🚀 Amigo bot запускается...")
    dp.include_router(router)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
