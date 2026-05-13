"""
Amigo Bot — AI Engine
Gemini 2.5 Flash: генерация уроков с пошаговыми блоками и вопросами, чат, оценка произношения.
"""

from __future__ import annotations

import asyncio
import base64
import json
import logging
import re
from typing import Any, Optional

from google import genai
from google.genai import types

from config import GEMINI_API_KEY, GEMINI_MODEL

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# Gemini AI инициализация
# ──────────────────────────────────────────────
import os
os.environ.pop("GOOGLE_API_KEY", None)
client = genai.Client(api_key=GEMINI_API_KEY)


def _get_base_config() -> types.GenerateContentConfig:
    return types.GenerateContentConfig(
        temperature=0.7,
        top_p=0.9,
        max_output_tokens=8192,
        system_instruction=(
            "You are Amigo, a friendly AI language tutor from Osh, Kyrgyzstan. "
            "You teach languages in a fun, engaging way with real-life examples. "
            "Always respond in the language requested by the user."
        ),
    )


def sanitize_for_telegram(text: str) -> str:
    """Удаляет все HTML-теги, которые Telegram не поддерживает в parse_mode=HTML."""
    if not isinstance(text, str):
        return str(text) if text is not None else ""

    # Markdown -> HTML
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'(?<![*\w])\*(.*?)\*(?![*\w])', r'<i>\1</i>', text)

    # Допустимые аналоги
    text = text.replace("<strong>", "<b>").replace("</strong>", "</b>")
    text = text.replace("<em>", "<i>").replace("</em>", "</i>")

    # Убираем неподдерживаемые теги
    text = re.sub(r'<br\s*/?>', '\n', text)
    text = re.sub(r'</?p>', '\n', text)
    text = re.sub(r'</?h[1-6]>', '\n', text)
    text = re.sub(r'</?(?:ul|ol|li|div|span|table|tr|td|th|hr|img|section|article|header|footer|nav|main)[^>]*>', '', text)

    # Убираем любые оставшиеся неподдерживаемые теги
    supported_tags = r'b|i|u|s|a|code|pre|spoiler|tg-spoiler|tg-emoji'
    text = re.sub(r'<(?!/?(' + supported_tags + r')[\s>])[^>]+>', '', text)

    # Проверка на баланс тегов (простейшая). Если не сходится — вырезаем все теги чтобы избежать краша.
    open_tags = len(re.findall(r'<[a-zA-Z]+[^>]*>', text))
    close_tags = len(re.findall(r'</[a-zA-Z]+>', text))
    if open_tags != close_tags:
        # Убираем все теги как fallback
        text = re.sub(r'<[^>]+>', '', text)

    return text


def _parse_json_safely(text: str) -> dict | None:
    """Безопасно парсит JSON из ответа ИИ."""
    text = text.strip()
    
    # Убираем markdown обёртки
    if "```json" in text:
        text = text.split("```json")[1].split("```")[0].strip()
    elif "```" in text:
        text = text.split("```")[1].split("```")[0].strip()
    
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Попробуем найти JSON-объект в тексте
        match = re.search(r'\{[\s\S]*\}', text)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
    return None


# ═══════════════════════════════════════════════════════
#  ГЕНЕРАЦИЯ УРОКА (интерактивный формат с блоками)
# ═══════════════════════════════════════════════════════

async def generate_lesson(topic: str, lang: str, target_lang: str, level: str) -> dict[str, Any]:
    """
    Генерирует урок в формате блоков (теория -> вопрос -> теория -> вопрос).
    Возвращает: {"title": "...", "blocks": [{"type": "intro", ...}, {"type": "practice", ...}]}
    """
    lang_names = {"ky": "Kyrgyz", "ru": "Russian", "en": "English"}
    target_lang_name = lang_names.get(target_lang, target_lang)
    explanation_lang = lang_names.get(lang, lang)

    level_labels = {"A1": "Beginner", "A2": "Elementary", "B1": "Intermediate"}
    level_label = level_labels.get(str(level), str(level))

    # Когда язык объяснения и изучаемый язык одинаковые (кастомный урок на одном языке)
    if lang == target_lang:
        teaching_instruction = (
            f"The ENTIRE lesson MUST be written in {explanation_lang}. "
            f"Do NOT use any other language. Do NOT add translations to other languages. "
            f"Teach the topic as if you are a native {explanation_lang} teacher "
            f"explaining to a student who already speaks {explanation_lang}. "
            f"Focus on grammar rules, vocabulary depth, and practical usage in {explanation_lang}."
        )
    else:
        teaching_instruction = (
            f"STRICT LANGUAGE RULES — follow exactly:\n"
            f"1. ALL text you write (explanations, questions, answers, intro, summary) MUST be in {explanation_lang}.\n"
            f"2. You are teaching {target_lang_name} to a student whose language is {explanation_lang}.\n"
            f"3. In vocabulary blocks: show {target_lang_name} word/phrase first, then ' — ', then {explanation_lang} translation.\n"
            f"   Example format: [word in {target_lang_name}] — [translation in {explanation_lang}]\n"
            f"4. In practice blocks: write questions and all answer options in {explanation_lang}.\n"
            f"5. DO NOT write paragraphs in {target_lang_name} only — always provide {explanation_lang} context.\n"
            f"6. NEVER respond in English unless {explanation_lang} is English."
        )

    prompt = f"""You are Amigo, an AI language tutor. Generate a highly interactive lesson.
The lesson must NOT be a wall of text. Break it down into logical blocks.
After every teaching block (vocabulary or grammar), you MUST add a 'practice' block to test the student immediately.

Topic: {topic}
Level: {level_label}

{teaching_instruction}

Return a JSON object with this EXACT structure:
{{
    "title": "Lesson title",
    "blocks": [
        {{
            "type": "intro",
            "content": "Engaging hook (1-2 sentences)"
        }},
        {{
            "type": "vocab",
            "content": "Teach 5-7 new words with examples. (Part 1)"
        }},
        {{
            "type": "practice",
            "question": "A multiple-choice question testing Vocab Part 1.",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Why this is correct."
        }},
        {{
            "type": "vocab",
            "content": "Teach 5-7 MORE new related words. (Part 2)"
        }},
        {{
            "type": "practice",
            "question": "A multiple-choice question testing Vocab Part 2.",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 1,
            "explanation": "Why this is correct."
        }},
        {{
            "type": "grammar",
            "content": "Teach a core grammar rule with 2 clear examples."
        }},
        {{
            "type": "practice",
            "question": "Test the core grammar rule.",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 2,
            "explanation": "Explanation here."
        }},
        {{
            "type": "grammar",
            "content": "Teach an advanced nuance, exception, or related grammar rule."
        }},
        {{
            "type": "practice",
            "question": "Test the advanced grammar rule.",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 3,
            "explanation": "Explanation here."
        }},
        {{
            "type": "dialogue",
            "content": "A substantive dialogue or reading passage combining all the new vocabulary and grammar."
        }},
        {{
            "type": "practice",
            "question": "Comprehension question 1 about the dialogue.",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 0,
            "explanation": "Explanation here."
        }},
        {{
            "type": "practice",
            "question": "Comprehension question 2 about the dialogue or critical thinking.",
            "options": ["Option A", "Option B", "Option C", "Option D"],
            "correct": 1,
            "explanation": "Explanation here."
        }},
        {{
            "type": "summary",
            "content": "Encouraging wrap-up in {explanation_lang}."
        }}
    ]
}}

RULES:
- Return ONLY valid JSON, no markdown outside json.
- Use ONLY plain text strings for content, NO formatting tags.
- The 'correct' field in practice blocks MUST be a 0-based integer (0 for A, 1 for B, etc.)
- Use EXACTLY 4 options for every practice question.
- Always include at least 3 'practice' blocks interleaved.
"""

    # Пытаемся использовать основную модель, при ошибках пробуем fallback
    models_to_try = [GEMINI_MODEL, "gemini-3.1-flash-lite-preview", "gemini-2.5-flash", "gemini-2.0-flash"]
    
    for attempt, current_model in enumerate(models_to_try):
        try:
            response = await client.aio.models.generate_content(
                model=current_model,
                contents=prompt,
                config=_get_base_config()
            )
            
            result = _parse_json_safely(response.text)
            if result and "blocks" in result:
                # Очищаем текст от неподдерживаемых тегов
                if "title" in result:
                    result["title"] = sanitize_for_telegram(result["title"])
                for block in result["blocks"]:
                    if "content" in block:
                        block["content"] = sanitize_for_telegram(block["content"])
                    if "question" in block:
                        block["question"] = sanitize_for_telegram(block["question"])
                    if "explanation" in block:
                        block["explanation"] = sanitize_for_telegram(block["explanation"])
                return result
            
            logger.warning(f"Попытка {attempt + 1} ({current_model}): JSON без нужных полей, повторяю...")
            
        except Exception as e:
            logger.error(f"Попытка {attempt + 1} ({current_model}) генерации: {e}")
        
        if attempt < 2:
            delay = [2, 5][attempt]
            await asyncio.sleep(delay)

    # Fallback — захардкоженный урок если ИИ совсем не работает
    logger.error("Все попытки генерации провалились, используем fallback-урок")
    return _get_fallback_lesson(topic, lang, target_lang)


def _get_fallback_lesson(topic: str, lang: str, target_lang: str) -> dict:
    """Запасной урок если ИИ не отвечает."""
    fallback = {
        "ru": {
            "title": f"Урок: {topic}",
            "blocks": [
                {"type": "intro", "content": f"Сегодня мы изучим тему \"{topic}\". К сожалению, ИИ временно недоступен. Попробуйте перезапустить урок позже."},
                {
                    "type": "practice", 
                    "question": "Вы поняли что происходит?", 
                    "options": ["Да", "Нет", "Не знаю", "Наверное"], 
                    "correct": 0, 
                    "explanation": "Отлично, сервера скоро восстановятся."
                },
                {"type": "summary", "content": "Конец запасного урока."}
            ]
        },
        "en": {
            "title": f"Lesson: {topic}",
             "blocks": [
                {"type": "intro", "content": f"Today we'll learn about \"{topic}\". Unfortunately, AI is temporarily unavailable. Please restart the lesson later."},
                {
                    "type": "practice", 
                    "question": "Did you understand?", 
                    "options": ["Yes", "No", "Not really", "Maybe"], 
                    "correct": 0, 
                    "explanation": "Great, servers will be back up soon."
                },
                {"type": "summary", "content": "End of fallback lesson."}
            ]
        },
    }
    return fallback.get(lang, fallback["ru"])


# ═══════════════════════════════════════════════════════
#  ЧАТ — с историей разговора per-user
# ═══════════════════════════════════════════════════════

# Изолированная история чата для каждого пользователя: {uid: [{"role": ..., "parts": [...]}]}
_chat_history: dict[int, list] = {}
_CHAT_HISTORY_MAX = 10  # Максимум сообщений в истории (5 пар user+model)


def clear_chat_history(uid: int) -> None:
    """Очищает историю чата пользователя (при смене урока, языка и т.д.)"""
    _chat_history.pop(uid, None)


async def chat_with_ai(user_message: str, lang: str, context: str = "", uid: int = 0) -> str:
    """Чат с ИИ с изолированной историей разговора на одного пользователя."""
    lang_map = {
        "ky": "Kyrgyz (кыргызча)",
        "ru": "Russian (русский язык)",
        "en": "English",
    }
    reply_lang = lang_map.get(lang, "Russian (русский язык)")

    # Системный промпт — строгое соблюдение языка
    system_prompt = (
        f"You are Amigo, an AI language tutor assistant. "
        f"CRITICAL RULE: You MUST respond ONLY in {reply_lang}. "
        f"NEVER switch to another language, even if the user writes in a different language. "
        f"You ONLY answer questions about language learning (Kyrgyz, Russian, English) and your features. "
        f"If asked about anything else, politely decline in {reply_lang}. "
        f"Be concise, friendly, and encouraging."
    )

    if context:
        system_prompt += f"\n\nCurrent lesson context (for reference): {context}"

    # Инициализируем историю если нет
    if uid not in _chat_history:
        _chat_history[uid] = []

    history = _chat_history[uid]

    # Добавляем сообщение пользователя в историю
    history.append({"role": "user", "parts": [{"text": user_message}]})

    # Обрезаем историю если слишком длинная (оставляем последние N сообщений)
    if len(history) > _CHAT_HISTORY_MAX:
        _chat_history[uid] = history[-_CHAT_HISTORY_MAX:]
        history = _chat_history[uid]

    # Строим единый prompt: системная инструкция + история в одной строке
    # Это надёжнее чем передавать Content-объекты, избегает Pydantic ошибок
    history_text = ""
    for msg in history[:-1]:  # все кроме последнего (текущего)
        role = "User" if msg["role"] == "user" else "Amigo"
        text = msg["parts"][0]["text"] if msg.get("parts") else ""
        history_text += f"\n{role}: {text}"

    full_prompt = system_prompt
    if history_text:
        full_prompt += f"\n\n--- Conversation history ---{history_text}\n---"
    full_prompt += f"\n\nUser: {user_message}\nAmigo:"

    try:
        config = _get_base_config()
        config.tools = [types.Tool(google_search=types.GoogleSearch())]

        models = [GEMINI_MODEL, "gemini-3.1-flash-lite-preview", "gemini-2.5-flash", "gemini-2.0-flash"]
        response = None
        
        for attempt, model in enumerate(models):
            try:
                response = await client.aio.models.generate_content(
                    model=model,
                    contents=full_prompt,
                    config=config
                )
                break
            except Exception as e:
                logger.warning(f"Ошибка чата на {model}: {e}")
                if attempt == len(models) - 1:
                    raise e
                    
        reply_text = response.text.strip() if response and response.text else ""
    except Exception as e:
        logger.error(f"Модели недоступны в чате: {e}")
        errors = {
            "ky": "⚠️ ИИ серверлери ашыкча жүктөлгөн. Сураныч, бир аз күтө туруңуз.",
            "ru": "⚠️ Серверы ИИ временно перегружены. Пожалуйста, подождите немного.",
            "en": "⚠️ AI servers are currently overloaded. Please wait a bit."
        }
        return errors.get(lang, errors["ru"])

    if reply_text:
        # Сохраняем ответ модели в историю пользователя
        _chat_history[uid].append({"role": "model", "parts": [{"text": reply_text}]})

    return sanitize_for_telegram(reply_text)







# ═══════════════════════════════════════════════════════
#  ПРОИЗНОШЕНИЕ
# ═══════════════════════════════════════════════════════

async def analyze_speech(audio_bytes: bytes, expected_text: str, lang: str) -> dict[str, Any]:
    """Анализ произношения по аудио."""
    lang_names = {"ky": "Kyrgyz", "ru": "Russian", "en": "English"}
    target_lang = lang_names.get(lang, lang)

    prompt = f"""You are a pronunciation assessor.

The user read this text aloud:
Expected: "{expected_text}"
Language: {target_lang}

Listen to the audio and return JSON:
{{
    "recognized_text": "what you heard",
    "accuracy_score": 85,
    "pronunciation_notes": "tips for improvement",
    "problem_words": ["words with issues"],
    "overall_feedback": "overall assessment"
}}

Score 0-100: 90-100=Excellent, 70-89=Good, 50-69=OK, 0-49=Needs practice"""

    try:
        audio_part = types.Part.from_bytes(data=audio_bytes, mime_type="audio/ogg")
        response = await client.aio.models.generate_content(
            model=GEMINI_MODEL,
            contents=[prompt, audio_part],
            config=_get_base_config()
        )
        
        result = _parse_json_safely(response.text)
        if result:
            return result
    except Exception as e:
        logger.error(f"Ошибка анализа произношения: {e}")
    
    return {
        "recognized_text": "",
        "accuracy_score": 0,
        "pronunciation_notes": "",
        "problem_words": [],
        "overall_feedback": "⚠️ Не удалось проанализировать запись.",
    }
