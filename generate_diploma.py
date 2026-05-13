import os
import sys
import time
import asyncio
from typing import List
from dotenv import load_dotenv
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from google import genai

load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    print("No API Key found")
    sys.exit(1)

client = genai.Client(api_key=API_KEY)

# Expanded to 22 sections to generate massive text and avoid dumping code.
SECTIONS = [
    {
        "title": "КИРИШҮҮ",
        "prompt": "ОшМУ үчүн дипломдук иштин 'Киришүү' бөлүмүн жаз. Актуалдуулугу, объектиси, предмети, максаты, милдеттери, практикалык маанилүүлүгү. Тема: 'Amigo: Жасалма интеллект (Gemini 3.1 Flash жана Nano Banana 3 Pro) негизинде тил үйрөтүүчү Telegram-ботту иштеп чыгуу'. Ош шаарындагы студенттердин чет тил үйрөнүү көйгөйлөрүнө токтол. Көлөмү: кеминде 1500 сөз. Эскертүү: текст адам жазгандай табигый, илимий-изилдөө стилинде болсун, шаблондук сөздөрдү ('Бул макалада', 'Жыйынтыктап айтканда') таптакыр колдонбо!"
    },
    {
        "title": "I БӨЛҮМ. ТИЛ ҮЙРӨТҮҮДӨГҮ ЗАМАНБАП ЫКМАЛАР ЖАНА ЖИ ТЕХНОЛОГИЯЛАРЫ",
        "subtitle": "1.1. Тил үйрөнүү процессиндеги көйгөйлөр жана заманбап чечимдер",
        "prompt": "ОшМУ үчүн дипломдук иштин '1.1. Тил үйрөнүү процессиндеги көйгөйлөр жана заманбап чечимдер' бөлүмүн жаз. Геймификация, микро-окутуу, Duolingo сыяктуу тиркемелердин кемчиликтери жана ЖИнин артыкчылыктары. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз, табигый илимий стилде жаз."
    },
    {
        "title": "",
        "subtitle": "1.2. ОшМУнун студенттеринин өзгөчөлүктөрү жана муктаждыктары",
        "prompt": "ОшМУнун студенттеринин өзгөчөлүктөрү, каржылык абалы, убактысынын тардыгы, академиялык мобилдүүлүк (Erasmus) талаптары жөнүндө кеңири анализ жаз. Эмне үчүн аларга акысыз Telegram-бот керек экендигин далилде. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз, табигый илимий стилде жаз."
    },
    {
        "title": "",
        "subtitle": "1.3. Telegram мессенжеринин билим берүүдөгү ролу",
        "prompt": "Telegram мессенжеринин архитектурасы, API мүмкүнчүлүктөрү жана анын Кыргызстандагы, өзгөчө Ош шаарындагы популярдуулугу. Мессенжердин ичинде билим берүүнүн (M-learning) артыкчылыктары. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "1.4. Aiogram 3.x асинхрондук фреймворкун анализдөө",
        "prompt": "Python'догу aiogram 3.x фреймворкунун мүмкүнчүлүктөрү. Эмне үчүн telebot (синхрондук) эмес, aiogram (асинхрондук) тандалды? Анын ылдамдыгы, масштабдалуусу. Терең техникалык анализ жаса. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "1.5. Google Gemini 3.1 Flash моделинин өзгөчөлүктөрү",
        "prompt": "Google Gemini 3.1 Flash моделинин архитектурасы, текст генерациялоо, контекстти түшүнүү мүмкүнчүлүктөрү. Анын ChatGPT жана башка моделдерден айырмасы жана тил үйрөтүүдөгү эффективдүүлүгү. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "1.6. Speech-to-Text жана произношениени баалоо",
        "prompt": "Gemini моделинин мультимодалдык мүмкүнчүлүгү: Speech-to-Text аркылуу произношениени баалоо. STT кантип иштейт, ЖИ студенттин айтылышындагы каталарды кантип таап, кеңеш берет. Терең техникалык анализ. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "1.7. Nano Banana 3 Pro модели жана визуалдык окутуу",
        "prompt": "Nano Banana 3 Pro модели, тексттен сүрөт генерациялоо (Text-to-Image). Эмне үчүн тил үйрөнүүдө визуалдык карточкалар (flashcards) маанилүү? Психологиялык факторлор жана API аркылуу интеграциялоо. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "II БӨЛҮМ. AMIGO СИСТЕМАСЫН ПРОЕКТИРӨӨ ЖАНА АРХИТЕКТУРАСЫ",
        "subtitle": "2.1. Системанын жалпы архитектурасы жана берилиштер агымы",
        "prompt": "Amigo ботунун жалпы архитектурасы. Telegram API, сервери, Firebase NoSQL базасы жана Gemini/Nano Banana API ортосундагы маалымат алмашуу (flow). Кардар-сервер архитектурасы, асинхрондук иштөө алгоритми. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "2.2. Cloud Firestore маалымат базасын долбоорлоо",
        "prompt": "NoSQL архитектурасынын артыкчылыктары. Cloud Firestore'догу users, lessons, active_lessons, translations коллекцияларынын структурасы. Маалыматтарды сактоо, окуу, издөө ылдамдыгы. Документке негизделген структуранын ийкемдүүлүгү. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "2.3. Маалыматтардын коопсуздугу жана купуялуулук",
        "prompt": "Боттогу колдонуучулардын маалыматтарын (жеке маалыматтар, үн билдирүүлөр) сактоодогу коопсуздук чаралары. API ачкычтарды (.env, serviceAccountKey.json) коргоо принциптери. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "2.4. Asynchronous programming жана Python'догу Event Loop",
        "prompt": "Python'до asyncio кандай иштейт? Event loop түшүнүгү. aiogram 3.x'теги Router, Dispatcher, Middleware түшүнүктөрү. Бот миңдеген колдонуучуларды кантип параллелдүү тейлейт? Терең техникалык анализ. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "2.5. Колдонуучу интерфейсин (UX/UI) долбоорлоо",
        "prompt": "Telegram интерфейси: ReplyKeyboardMarkup, InlineKeyboardMarkup. Көп тилдүүлүк (i18n) кантип ишке ашты? Колдонуучунун сапары (User Journey) жана боттун навигациясы. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "2.6. Окутуу методологиясын программалык алгоритмдерге айландыруу",
        "prompt": "CEFR (A1, A2, B1) стандарттарына ылайык окуу программасын (Curriculum) алгоритмдештирүү. Сабактардын ырааттуулугу, сөздөрдү кайталоо интервалдары жана тесттен өтүү (80% босогосу) логикасы. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "III БӨЛҮМ. ПРАКТИКАЛЫК ИШКЕ АШЫРУУ ЖАНА ХОСТИНГ",
        "subtitle": "3.1. Жасалма интеллект кыймылдаткычын иштеп чыгуу (ai_engine)",
        "prompt": "Python'до Gemini API'ни чакыруу, JSON форматта сабактардын генерациясын талап кылуу промпттору (prompt engineering). Динамикалык 13-блоктук сабак генерациясы: сөздүк, грамматика, диалог жана тесттер. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "3.2. Rate limits көйгөйлөрү жана Fallback механизмдери",
        "prompt": "Google API'деги Rate limits (429 RESOURCE_EXHAUSTED) көйгөйлөрү жана аларды чечүү үчүн Fallback (запасной) моделдерди (Flash -> Flash-Lite -> 2.0-Flash) колдонуу архитектурасы. Үзгүлтүксүз иштөөнү камсыздоо. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "3.3. Аудио иштетүү жана OGG форматты конвертациялоо",
        "prompt": "Telegram'дан ogg форматтагы үндү алуу, byte форматка которуу, Gemini 3.1 Flash'ке берүү жана баалоо алгоритми. Кантип балл эсептелет жана 피дбек берилет. Үндү серверде убактылуу сактоо жана тазалоо процесстери. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "3.4. Жетишкендиктер жана Лидерборд системасы",
        "prompt": "Колдонуучулардын мотивациясын көтөрүү үчүн XP (Experience Points), Streak (күнүмдүк кирүү) жана Рейтинг (Leaderboard) системаларын программалоо. Firestore'до татаал сорттоо сурамдары. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "3.5. Ботту тестирлөө жана оптималдаштыруу",
        "prompt": "Amigo ботун реалдуу колдонуучулар менен тестирлөө (Alpha/Beta testing). Жүктөмдү көтөрүү (Load testing) жана табылган багдарды (карама-каршылыктарды, HTML форматтоо каталарын) оңдоо процесстери. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "",
        "subtitle": "3.6. PythonAnywhere серверине жайгаштыруу (Deployment)",
        "prompt": "Даяр болгон ботту PythonAnywhere булуттук хостингине кантип жүктөө керек? Виртуалдык чөйрө (virtualenv) түзүү, requirements.txt орнотуу, Always-on task аркылуу ботту тынымсыз иштетүү. Деталдуу инструкция. Көлөмү: кеминде 1500 сөз. AI шаблондорсуз."
    },
    {
        "title": "КОРУТУНДУ",
        "prompt": "Дипломдук иштин жалпы корутундусу. Amigo боту ОшМУнун студенттерине кандай пайда алып келди? Теориялык жана практикалык максаттар кандайча аткарылды? ЖИ технологияларынын келечеги жана долбоорду мындан ары өнүктүрүү пландары. Көлөмү: кеминде 1200 сөз. AI шаблондорсуз."
    }
]

def format_document(doc):
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Times New Roman'
    font.size = Pt(14)
    paragraph_format = style.paragraph_format
    paragraph_format.line_spacing = 1.5
    paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for section in doc.sections:
        section.top_margin = Cm(2)
        section.bottom_margin = Cm(2)
        section.left_margin = Cm(3)
        section.right_margin = Cm(1.5)

async def generate_section(prompt: str) -> str:
    max_retries = 10
    for attempt in range(max_retries):
        try:
            print(f"Requesting from Gemini 3.1 Pro (Attempt {attempt+1})...")
            response = await client.aio.models.generate_content(
                model='gemini-3.1-pro-preview', # Correct model string
                contents=prompt + "\n\nCRITICAL: DO NOT use introductory phrases like 'Here is the section'. Just return the academic text directly. Write deeply, provide detailed explanations. No AI cliches."
            )
            print("Successfully generated text. Waiting 25 seconds for rate limits...")
            await asyncio.sleep(25) 
            return response.text
        except Exception as e:
            print(f"Error: {e}. Retrying in 25 seconds...")
            await asyncio.sleep(25)
    
    raise Exception("CRITICAL: Failed to generate section after 10 attempts due to API limits. Exiting.")

async def main():
    doc = Document()
    format_document(doc)
    
    # Title Page
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run("КЫРГЫЗ РЕСПУБЛИКАСЫНЫН БИЛИМ БЕРҮҮ ЖАНА ИЛИМ МИНИСТРЛИГИ\n").bold = True
    p.add_run("ОШ МАМЛЕКЕТТИК УНИВЕРСИТЕТИ\n\n\n\n").bold = True
    p.add_run("ДИПЛОМДУК ИШ\n\n").bold = True
    
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.add_run("Тема: «Amigo: Жасалма интеллект (Gemini 3.1 Flash жана Nano Banana 3 Pro) негизинде тил үйрөтүүчү Telegram-ботту иштеп чыгуу»\n\n\n\n\n").bold = True

    doc.add_page_break()

    for idx, sec in enumerate(SECTIONS):
        print(f"Generating section {idx+1}/{len(SECTIONS)}...")
        
        if sec.get("title"):
            h = doc.add_heading(sec["title"], level=1)
            h.alignment = WD_ALIGN_PARAGRAPH.CENTER
            
        if sec.get("subtitle"):
            h2 = doc.add_heading(sec["subtitle"], level=2)
            
        content = await generate_section(sec["prompt"])
        
        # Add paragraphs
        for p_text in content.split('\n'):
            if p_text.strip():
                p = doc.add_paragraph(p_text.strip())
                p.paragraph_format.first_line_indent = Cm(1.25)
        
        doc.add_page_break()

    # Appending ONLY a small snippet of code with explanation, so we don't dump 50 pages of raw code.
    doc.add_heading("ТИРКЕМЕЛЕР (ПРИЛОЖЕНИЯ)", level=1)
    doc.add_heading("Тиркеме А. Системанын негизги функцияларынын үзүндүсү", level=2)
    p_expl = doc.add_paragraph("Төмөндө долбоордун эң негизги логикасын чагылдырган коддун айрым үзүндүлөрү (фрагменттери) берилди. Толук баштапкы код (source code) GitHub репозиторийинде сакталат.")
    p_expl.paragraph_format.first_line_indent = Cm(1.25)
    
    try:
        with open("ai_engine.py", "r", encoding="utf-8") as f:
            code = f.read()
            lines = code.split("\n")
            # Only take the first 100 lines
            chunk = "\n".join(lines[:100])
            p = doc.add_paragraph(chunk)
            p.style.font.size = Pt(10)
    except:
        pass

    filename = "Amigo_Diploma_OshSU_2.docx"
    doc.save(filename)
    print(f"Successfully generated {filename}")

if __name__ == "__main__":
    asyncio.run(main())
