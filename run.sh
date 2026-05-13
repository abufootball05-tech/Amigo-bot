#!/bin/bash
# ──────────────────────────────────────────────
# Amigo Bot — Скрипт запуска
# Используется как для ручного запуска, так и для PythonAnywhere Always-on task
# ──────────────────────────────────────────────

# Переходим в папку скрипта (важно для Always-on task)
cd "$(dirname "$0")" || exit 1

# Проверяем наличие venv
if [ ! -d "venv" ]; then
    echo "❌ venv не найден. Сначала запусти: bash deploy.sh"
    exit 1
fi

# Проверяем наличие .env
if [ ! -f ".env" ]; then
    echo "❌ .env не найден. Сначала запусти: bash deploy.sh"
    exit 1
fi

# Проверяем serviceAccountKey
if [ ! -f "serviceAccountKey.json" ]; then
    echo "❌ serviceAccountKey.json не найден. Загрузи его из Firebase Console."
    exit 1
fi

# Активируем venv и запускаем
# shellcheck disable=SC1091
source venv/bin/activate

echo "🚀 Запуск Amigo Bot..."
exec python main.py
