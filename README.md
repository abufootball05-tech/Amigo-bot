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

### 1. Репозиторийди клондоо

```bash
git clone https://github.com/abufootball05-tech/Amigo-bot.git
cd Amigo-bot
```

### 2. Виртуалдык чөйрө түзүү

```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate
```

### 3. Көз карандылыктарды орнотуу

```bash
pip install -r requirements.txt
```

### 4. Конфигурация

`.env` файлын түзүңүз (репозиторийде жок — коопсуздук үчүн):

```env
BOT_TOKEN=your_telegram_bot_token_from_botfather
GEMINI_API_KEY=your_google_gemini_api_key
FIREBASE_PROJECT_ID=your_firebase_project_id
FIREBASE_CREDENTIALS_PATH=serviceAccountKey.json
```

Жана Firebase'ден `serviceAccountKey.json` файлын алып, долбоордун тамырына коюңуз.

### 5. Ботту иштетүү

```bash
python main.py
```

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
