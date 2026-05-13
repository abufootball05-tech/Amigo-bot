# 🎓 Amigo Bot

**Дипломная работа студента Ош Мамлекеттик Университетинин**
**Студент: Абдырахманов Абдыкадыр**

Тема: «Amigo: Жасалма интеллект (Google Gemini) негизинде тил үйрөтүүчү Telegram-ботту иштеп чыгуу»

---

## 📖 Долбоор жөнүндө / О проекте

**Amigo** — бул Telegram аркылуу иштеген, жасалма интеллект (Google Gemini API) негизинде иштеген тил үйрөнүү боту. Бот кыргыз, орус жана англис тилдерин үйрөтөт.

**Amigo** — это Telegram-бот для изучения языков с использованием искусственного интеллекта (Google Gemini API). Бот обучает кыргызскому, русскому и английскому языкам.

---

## ✨ Негизги функциялар / Основные функции

- 📚 **Интерактивные микро-уроки** — каждый урок состоит из 13 блоков (вводная часть, лексика, грамматика, диалоги, проверочные вопросы)
- 🌐 **3 тилди колдойт** — кыргыз, орус, англис тилдер (интерфейс жана үйрөнүү тилдери)
- 🎯 **CEFR деңгээлдер** — A1 (Башталгыч), A2 (Орто), B1 (Жогорку)
- ✏️ **Жеке темалар** — колдонуучу өзү каалаган тема боюнча сабак ала алат
- 🎙 **Айтылышты текшерүү** — Gemini Speech-to-Text аркылуу
- 🤖 **AI-чат** — суроолорго жооп берүүчү ИИ жардамчысы
- 🏆 **Геймификация** — XP, деңгээл, күнүмдүк серия (streak), Топ-10 рейтинг
- 💾 **Сабактарды сактоо** — токтотулган сабакты кийинчерээк улантуу мүмкүнчүлүгү

---

## 🛠 Колдонулган технологиялар / Технологический стек

| Компонент | Технология |
|-----------|------------|
| Бот фреймворку | [aiogram 3.15](https://docs.aiogram.dev/) (async Python) |
| Жасалма интеллект | Google Gemini API ([google-genai](https://pypi.org/project/google-genai/)) |
| Маалымат базасы | Google Cloud Firestore |
| Хостинг | PythonAnywhere |
| Тил | Python 3.11+ |

---

## 📁 Долбоордун структурасы / Структура проекта

```
Amigo/
├── main.py                    # Боттун негизги логикасы (handlers, callbacks)
├── ai_engine.py               # Gemini API интеграциясы (сабак генерациялоо, чат, айтылыш)
├── database_handler.py        # Firestore менен async иштөө
├── config.py                  # Конфигурация (.env, Firebase, Gemini)
├── keyboards.py               # Telegram клавиатуралар
├── curriculum.py              # CEFR программасы (A1/A2/B1)
├── requirements.txt           # Python көз карандылыктары
├── firebase.json              # Firebase долбоор конфигурациясы
└── firestore.indexes.json     # Firestore индекстери
```

---

## 🚀 Орнотуу жана иштетүү / Установка и запуск

### ⚡ Быстрый старт (1 команда)

```bash
git clone https://github.com/abufootball05-tech/Amigo-bot.git && cd Amigo-bot && bash deploy.sh
```

После этого:
1. Заполни `.env` своими ключами: `nano .env`
2. Загрузи `serviceAccountKey.json` (из Firebase Console) в папку проекта
3. Запусти бота: `bash run.sh`

### 📋 Ручная установка (по шагам)

```bash
# 1. Клонируем
git clone https://github.com/abufootball05-tech/Amigo-bot.git
cd Amigo-bot

# 2. Виртуальное окружение
python3 -m venv venv
source venv/bin/activate   # Linux/Mac
# venv\Scripts\activate    # Windows

# 3. Зависимости
pip install -r requirements.txt

# 4. Конфигурация — создай .env (см. .env.example)
cp .env.example .env
nano .env

# 5. Загрузи serviceAccountKey.json (Firebase Console → Service accounts)

# 6. Запуск
python main.py
```

### 🔑 Где взять ключи

| Ключ | Где получить |
|------|--------------|
| `BOT_TOKEN` | [@BotFather](https://t.me/BotFather) в Telegram |
| `GEMINI_API_KEY` | [Google AI Studio](https://aistudio.google.com/app/apikey) |
| `serviceAccountKey.json` | Firebase Console → Project Settings → Service accounts → Generate new private key |
| `FIREBASE_PROJECT_ID` | Firebase Console → Project Settings → Project ID |

---

## ☁️ Деплой на PythonAnywhere

### Один шаг — открой Bash-консоль на PythonAnywhere:

```bash
git clone https://github.com/abufootball05-tech/Amigo-bot.git && cd Amigo-bot && bash deploy.sh
```

### Затем:

1. **Заполни конфигурацию:**
   ```bash
   nano .env
   ```
   Вставь свои `BOT_TOKEN` и `GEMINI_API_KEY`, сохрани (Ctrl+O, Enter, Ctrl+X).

2. **Загрузи `serviceAccountKey.json`:**
   - На PythonAnywhere открой `Files` → перейди в `~/Amigo-bot/`
   - Нажми `Upload a file` → выбери `serviceAccountKey.json`

3. **Настрой Always-on task** (нужен платный план):
   - Зайди в `Tasks` → `Add a new task`
   - В поле Command вставь (замени `YOURUSERNAME`):
     ```
     /home/YOURUSERNAME/Amigo-bot/venv/bin/python /home/YOURUSERNAME/Amigo-bot/main.py
     ```
   - Нажми `Create`

4. **Готово!** Бот работает 24/7.

### 💡 Тестовый запуск (без Always-on)

В Bash-консоли PythonAnywhere:

```bash
cd ~/Amigo-bot
bash run.sh
```

Бот будет работать, пока открыта консоль.

### ⚠️ Важно для бесплатного аккаунта

На бесплатном плане PythonAnywhere есть **whitelist для интернет-запросов**. Убедись, что в whitelist есть:
- `api.telegram.org` ✅ (есть по умолчанию)
- `generativelanguage.googleapis.com` (для Gemini)
- `firestore.googleapis.com` (для Firebase)

Если каких-то нет — нужен платный план **Hacker** ($5/мес) для свободного доступа в интернет.

---

## 🗄 Firestore коллекциялары / Коллекции базы данных

- **`users`** — колдонуучулардын маалыматтары (XP, level, streak, progress_by_lang)
- **`users/{uid}/active_lessons`** — токтотулган сабактар
- **`translations`** — UI котормолору (кэшке салынат)
- **`buttons`** — динамикалык клавиатуралардын баскычтары

---

## 🎓 Илимий жетекчи / Научный руководитель

Ош Мамлекеттик Университети

---

## ⚖️ Лицензия / Лицензия

Дипломдук иш үчүн түзүлгөн. Бардык укуктар автордо.

Учебный/дипломный проект. Все права принадлежат автору.

---

## 📞 Байланыш / Контакты

Telegram bot: [@amigonlng_bot](https://t.me/amigonlng_bot)
