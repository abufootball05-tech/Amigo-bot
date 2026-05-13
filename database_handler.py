"""
Amigo Bot — Database Handler (ASYNC)
Все вызовы Firestore обёрнуты в asyncio.to_thread() чтобы не блокировать event loop.
Коллекции: users, translations, buttons
"""

from __future__ import annotations

import asyncio
import datetime
from typing import Any, Optional

from google.cloud.firestore_v1 import DocumentSnapshot, ArrayUnion, Increment
from google.cloud.firestore_v1.base_query import FieldFilter
from config import db, DEFAULT_LANGUAGE


# ──────────────────────────────────────────────
# Вспомогательная функция — запуск блокирующего вызова в потоке
# ──────────────────────────────────────────────

async def _db(fn, *args, **kwargs):
    """Запускает синхронный Firestore вызов в ThreadPoolExecutor, не блокируя event loop."""
    return await asyncio.to_thread(fn, *args, **kwargs)


# ═══════════════════════════════════════════════════════
#  USERS
# ═══════════════════════════════════════════════════════

async def get_user(uid: int) -> Optional[dict[str, Any]]:
    """Firestore'дон колдонуучуну uid боюнча алуу (async)."""
    ref = db.collection("users").document(str(uid))
    doc: DocumentSnapshot = await _db(ref.get)
    if doc.exists:
        return doc.to_dict()
    return None


async def create_user(uid: int, name: str, lang: str = DEFAULT_LANGUAGE, username: str = "") -> dict[str, Any]:
    """Создание нового пользователя."""
    user_data: dict[str, Any] = {
        "uid": uid,
        "name": name,
        "username": username,  # Telegram @username (может быть пустым)
        "lang": lang,
        "target_lang": "en",
        "course_level": "A1",
        "course_index": 0,
        # Прогресс по каждому изучаемому языку отдельно
        "progress_by_lang": {
            "en": {"course_level": "A1", "course_index": 0},
            "ru": {"course_level": "A1", "course_index": 0},
            "ky": {"course_level": "A1", "course_index": 0},
        },
        "topics_passed": 0,
        "tests_taken": 0,
        "tests_passed": 0,
        "xp": 0,
        "level": 1,
        "streak_days": 0,
        "last_active_date": "",
        "learned_words": [],
        "lessons_completed": [],
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    ref = db.collection("users").document(str(uid))
    await _db(ref.set, user_data)
    return user_data


async def update_user_info(uid: int, name: str, username: str) -> None:
    """Обновляет имя и username пользователя при каждом /start (async)."""
    ref = db.collection("users").document(str(uid))
    await _db(ref.set, {"name": name, "username": username}, merge=True)


async def update_progress(uid: int, xp: int, lesson_id: str | None = None) -> None:
    """XP кошуу, деңгээл текшерүү (async)."""
    ref = db.collection("users").document(str(uid))
    update_payload: dict[str, Any] = {"xp": xp}

    if lesson_id:
        update_payload["lessons_completed"] = ArrayUnion([lesson_id])

    # Деңгээл эсептөө: ар бир 100 XP = 1 деңгээл
    new_level = max(1, xp // 100 + 1)
    update_payload["level"] = new_level

    await _db(ref.update, update_payload)


async def set_user_language(uid: int, lang: str) -> None:
    """Колдонуучунун интерфейс тилин өзгөртүү (async)."""
    ref = db.collection("users").document(str(uid))
    await _db(ref.update, {"lang": lang})


async def set_user_target_language(uid: int, target_lang: str) -> None:
    """Колдонуучунун үйрөнүүчү тилин (target_lang) өзгөртүү (async)."""
    ref = db.collection("users").document(str(uid))
    await _db(ref.set, {"target_lang": target_lang}, merge=True)


async def set_user_course_level(uid: int, target_lang: str, course_level: str) -> None:
    """Тил жана деңгээлди сактоо. Прогресс per-language + миграция старых пользователей (async)."""
    user = await get_user(uid)
    progress = user.get("progress_by_lang", {}) if user else {}

    lang_progress = progress.get(target_lang)

    if lang_progress is None:
        # Миграция старого пользователя без progress_by_lang:
        # Если target_lang и course_level совпадают с тем что было сохранено,
        # сохраняем существующий course_index, не обнуляем прогресс.
        if (user and user.get("target_lang") == target_lang
                and user.get("course_level") == course_level):
            lang_progress = {
                "course_level": course_level,
                "course_index": user.get("course_index", 0),
            }
        else:
            lang_progress = {"course_level": course_level, "course_index": 0}
    elif lang_progress.get("course_level") != course_level:
        # Сменили уровень — сбрасываем только курсовой индекс этого уровня
        lang_progress = {"course_level": course_level, "course_index": 0}
    # Иначе тот же язык + тот же уровень — сохраняем progress без изменений

    progress[target_lang] = lang_progress

    ref = db.collection("users").document(str(uid))
    await _db(ref.set, {
        "target_lang": target_lang,
        "course_level": lang_progress["course_level"],
        "course_index": lang_progress["course_index"],
        "progress_by_lang": progress,
    }, merge=True)


async def record_test_attempt(uid: int, passed: bool) -> None:
    """Тест статистикасын сактоо (async)."""
    payload: dict = {"tests_taken": Increment(1)}
    if passed:
        payload["tests_passed"] = Increment(1)
    ref = db.collection("users").document(str(uid))
    await _db(ref.set, payload, merge=True)


async def update_course_progress(uid: int, is_custom: bool = False) -> None:
    """course_index +1 для общего поля (если не кастомный) и всегда увеличиваем кол-во тем."""
    user = await get_user(uid)
    if not user:
        return

    payload: dict[str, Any] = {"topics_passed": Increment(1)}

    if not is_custom:
        target_lang = user.get("target_lang", "en")
        progress = user.get("progress_by_lang", {})
        lang_progress = progress.get(target_lang, {"course_level": "A1", "course_index": 0})
        lang_progress["course_index"] = lang_progress.get("course_index", 0) + 1
        progress[target_lang] = lang_progress

        payload["course_index"] = Increment(1)
        payload["progress_by_lang"] = progress

    ref = db.collection("users").document(str(uid))
    await _db(ref.set, payload, merge=True)


async def update_streak(uid: int) -> int:
    """Обновляет streak пользователя (async)."""
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")
    user = await get_user(uid)
    if not user:
        return 0

    last_active = user.get("last_active_date", "")
    streak = user.get("streak_days", 0)

    if last_active == today:
        return streak  # Уже был сегодня

    yesterday = (
        datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1)
    ).strftime("%Y-%m-%d")

    if last_active == yesterday:
        streak += 1
    else:
        streak = 1

    ref = db.collection("users").document(str(uid))
    await _db(ref.set, {
        "last_active_date": today,
        "streak_days": streak,
    }, merge=True)

    return streak


async def save_learned_words(uid: int, words: list[str]) -> None:
    """Слова сохранить (async)."""
    ref = db.collection("users").document(str(uid))
    await _db(ref.set, {"learned_words": ArrayUnion(words)}, merge=True)


async def save_active_lesson(uid: int, lesson_id: str, state_data: dict) -> None:
    """Сохранение недопройденного урока в подколлекцию active_lessons."""
    ref = db.collection("users").document(str(uid)).collection("active_lessons").document(lesson_id)
    await _db(ref.set, {
        "state": state_data,
        "updated_at": datetime.datetime.now(datetime.timezone.utc).isoformat()
    })


async def get_active_lessons(uid: int) -> dict[str, dict]:
    """Получение всех недопройденных уроков пользователя."""
    def _fetch():
        ref = db.collection("users").document(str(uid)).collection("active_lessons")
        return [doc for doc in ref.stream()]

    docs = await asyncio.to_thread(_fetch)
    lessons = {}
    for doc in docs:
        data = doc.to_dict()
        if "state" in data:
            lessons[doc.id] = data["state"]
    return lessons


async def delete_active_lesson(uid: int, lesson_id: str) -> None:
    """Удаление недопройденного урока."""
    ref = db.collection("users").document(str(uid)).collection("active_lessons").document(lesson_id)
    await _db(ref.delete)


async def get_leaderboard(limit: int = 10) -> list[dict[str, Any]]:
    """XP боюнча рейтинг тизмеси (async, итерация stream полностью в thread)."""
    def _fetch():
        query = (
            db.collection("users")
            .order_by("xp", direction="DESCENDING")
            .limit(limit)
        )
        # Собираем ВСЕ документы внутри thread, не в event loop
        return [doc.to_dict() for doc in query.stream()]

    return await asyncio.to_thread(_fetch)


# ═══════════════════════════════════════════════════════
#  TRANSLATIONS  (UI тексттери)
# ═══════════════════════════════════════════════════════

_translations_cache: dict[str, dict[str, str]] = {}


async def get_translation(key: str, lang: str) -> str:
    """UI текстин алуу, кэш менен (async)."""
    if key in _translations_cache:
        return _translations_cache[key].get(lang, key)

    ref = db.collection("translations").document(key)
    doc = await _db(ref.get)
    if doc.exists:
        data = doc.to_dict()
        _translations_cache[key] = data
        return data.get(lang, key)
    return key


def clear_translations_cache() -> None:
    """Котормо кэшин тазалоо."""
    _translations_cache.clear()


# ═══════════════════════════════════════════════════════
#  BUTTONS  (Динамикалык клавиатура)
# ═══════════════════════════════════════════════════════

async def get_buttons(screen: str, lang: str) -> list[dict[str, str]]:
    """Белгилүү экран үчүн баскычтарды алуу (async)."""
    ref = db.collection("buttons").document(screen)
    doc = await _db(ref.get)
    if not doc.exists:
        return []

    data = doc.to_dict()
    buttons_raw: list[dict] = data.get("buttons", [])

    result = []
    for btn in buttons_raw:
        text = btn.get(f"text_{lang}", btn.get("text_ky", ""))
        result.append({
            "text": f"{btn.get('emoji', '')} {text}".strip(),
            "callback_data": btn.get("callback_data", ""),
        })
    return result
