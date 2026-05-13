#!/bin/bash
# ──────────────────────────────────────────────
# Amigo Bot — One-command deploy script
# Для PythonAnywhere (или любой Linux/Bash)
# Использование: bash deploy.sh
# ──────────────────────────────────────────────

set -e  # выход при любой ошибке

# Цвета для логов
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # без цвета

echo -e "${BLUE}"
echo "╔════════════════════════════════════════════════╗"
echo "║   🚀 Amigo Bot — Автоматическая установка     ║"
echo "║   Дипломный проект ОшМУ                       ║"
echo "╚════════════════════════════════════════════════╝"
echo -e "${NC}"

# ──────────────────────────────────────────────
# 1. Определяем Python (PythonAnywhere использует python3.10)
# ──────────────────────────────────────────────
echo -e "${BLUE}[1/5]${NC} Поиск подходящей версии Python..."

PYTHON_CMD=""
for cmd in python3.11 python3.10 python3.9 python3; do
    if command -v "$cmd" &> /dev/null; then
        PYTHON_CMD="$cmd"
        echo -e "${GREEN}✓${NC} Найден: $($cmd --version)"
        break
    fi
done

if [ -z "$PYTHON_CMD" ]; then
    echo -e "${RED}✗ Python 3 не найден! Установите Python 3.9+${NC}"
    exit 1
fi

# ──────────────────────────────────────────────
# 2. Создание виртуального окружения
# ──────────────────────────────────────────────
echo -e "${BLUE}[2/5]${NC} Создание виртуального окружения..."

if [ -d "venv" ]; then
    echo -e "${YELLOW}!${NC} Папка venv уже существует, удаляю старую..."
    rm -rf venv
fi

$PYTHON_CMD -m venv venv
echo -e "${GREEN}✓${NC} venv создан"

# ──────────────────────────────────────────────
# 3. Установка зависимостей
# ──────────────────────────────────────────────
echo -e "${BLUE}[3/5]${NC} Установка зависимостей (это может занять 1-3 минуты)..."

# shellcheck disable=SC1091
source venv/bin/activate

pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet

echo -e "${GREEN}✓${NC} Зависимости установлены"

# ──────────────────────────────────────────────
# 4. Создание .env шаблона
# ──────────────────────────────────────────────
echo -e "${BLUE}[4/5]${NC} Проверка конфигурации..."

if [ ! -f .env ]; then
    cat > .env <<'EOF'
# ──────────────────────────────────────────────
# Telegram Bot Token
# Получи у @BotFather в Telegram: https://t.me/BotFather
# ──────────────────────────────────────────────
BOT_TOKEN=YOUR_TELEGRAM_BOT_TOKEN_HERE

# ──────────────────────────────────────────────
# Google Gemini API Key
# Получи: https://aistudio.google.com/app/apikey
# ──────────────────────────────────────────────
GEMINI_API_KEY=YOUR_GEMINI_API_KEY_HERE

# ──────────────────────────────────────────────
# Firebase / Firestore
# Project ID: видно в Firebase Console
# Credentials path: путь к serviceAccountKey.json
# ──────────────────────────────────────────────
FIREBASE_PROJECT_ID=your-firebase-project-id
FIREBASE_CREDENTIALS_PATH=serviceAccountKey.json
EOF
    echo -e "${YELLOW}!${NC} Создан шаблон .env — заполни своими ключами!"
    NEED_ENV_EDIT=1
else
    echo -e "${GREEN}✓${NC} .env уже существует"
    NEED_ENV_EDIT=0
fi

if [ ! -f serviceAccountKey.json ]; then
    echo -e "${YELLOW}!${NC} serviceAccountKey.json НЕ НАЙДЕН"
    echo -e "${YELLOW}  Скачай из Firebase Console:${NC}"
    echo "   Project Settings → Service accounts → Generate new private key"
    NEED_FIREBASE=1
else
    echo -e "${GREEN}✓${NC} serviceAccountKey.json найден"
    NEED_FIREBASE=0
fi

# Делаем скрипты исполняемыми
chmod +x run.sh 2>/dev/null || true

# ──────────────────────────────────────────────
# 5. Финальные инструкции
# ──────────────────────────────────────────────
echo -e "${BLUE}[5/5]${NC} Готово!"
echo ""
echo -e "${GREEN}╔════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║   ✅ Установка завершена!                     ║${NC}"
echo -e "${GREEN}╚════════════════════════════════════════════════╝${NC}"
echo ""

if [ "$NEED_ENV_EDIT" = "1" ] || [ "$NEED_FIREBASE" = "1" ]; then
    echo -e "${YELLOW}⚠️  Прежде чем запускать бота:${NC}"
    [ "$NEED_ENV_EDIT" = "1" ] && echo "  1. Заполни .env своими ключами:   nano .env"
    [ "$NEED_FIREBASE" = "1" ] && echo "  2. Загрузи serviceAccountKey.json в эту папку"
    echo ""
fi

echo -e "${BLUE}🚀 Запуск бота:${NC}"
echo "   bash run.sh"
echo ""
echo -e "${BLUE}🔁 Для постоянной работы на PythonAnywhere (Always-on task):${NC}"
echo "   Tasks → Add a new task"
echo "   Command: $(pwd)/venv/bin/python $(pwd)/main.py"
echo ""
