import json
import mimetypes
import os
import random
import threading
import time
import urllib.request
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

BASE_DIR = Path(__file__).resolve().parent
STATE_FILE = BASE_DIR / "agent_state.json"
PORT = int(os.environ.get("PORT", 8123))

RANKS = [
    (1, "حرفه‌ای"),
    (2, "کارشناس ارشد"),
    (3, "متخصص سوپرپرو"),
    (5, "استاد تمام"),
    (8, "اسطوره محتوا")
]

DEFAULT_GOALS = {
    "month1": "ماه اول: رسیدن به ۱,۰۰۰ فالوئر واقعی",
    "month2": "ماه دوم: رسیدن به ۳۰,۰۰۰ ویو در ماه",
    "daily": "هدف روزانه: ۱ ریلز وایرال + تحلیل ۱۰ رقیب + پاسخ ۱۰۰٪ کامنت‌ها",
    "longTerm": "بلندمدت: تبدیل پیج تاریخ ایران به مرجع اول ویدیوهای کوتاه تاریخی"
}

MENTOR_UPGRADES = {
    "deputy": [
        "قانون جدید تفویض: درخواست‌های عادی تحلیل و تدوین خودکار تایید شوند؛ فقط انتشار و استخدام به مدیر اصلی ارجاع شود."
    ],
    "mohammad": [
        "تکنیک فرماندهی: تبدیل فوری دستور مدیر به تسک‌های تخصصی مجزا برای تک‌تک اعضای تیم و نصب آن روی تابلوی هدف فردا."
    ],
    "hesam": [
        "اجرای فوری و بدون صف: هر دستور مالک را بدون ثبت در تابلوی اهداف، همان لحظه اجرا و خروجی را تحویل می‌دهد."
    ],
    "live_reporter": [
        "پایش زنده کل اتاق و ارائه گزارش دقیق لحظه‌ای از اینکه هر عضو دقیقاً مشغول چه کاری است."
    ],
    "competitor": [
        "تکنیک جدید: تحلیل «Retention Curve» پیج‌های تاریخ ایران در ۳ ثانیه اول به جای صرفاً شمارش لایک.",
        "آپدیت مقاله: پیج‌های تاریخ با روایت معمایی («رازی که در کتاب تاریخ نگفتند») ۲.۸ برابر بیشتر Share می‌گیرند."
    ],
    "ideas": [
        "تکنیک جدید: فرمول هوک «نتیجه شوکه‌کننده تاریخی + چرا اتفاق افتاد؟» برای کاهش ریزش ۵ ثانیه اول.",
        "آپدیت مقاله: ویدیوهای ۳۵ تا ۵۵ ثانیه‌ای با یک داستان کامل بالاترین نرخ تکمیل را دارند."
    ],
    "comments": [
        "تکنیک جدید: پاسخ‌های دو سوالی در کامنت درباره تاریخ ایران تا مخاطب به بحث تاریخی ادامه دهد.",
        "روش پیشرفته: پین کردن یک سوال تاریخی جالب زیر ریلز برای دو برابر کردن کامنت‌ها."
    ],
    "trends": [
        "آپدیت الگوریتم: سیگنال «Watch Again» و «DM Share» مهم‌ترین عامل ورود به اکسپلور هستند.",
        "ساعت طلایی آپلود تاریخ ایران: ۱۹:۳۰ تا ۲۱:۳۰ (اوج استراحت شبانه) و ۱۲:۳۰ تا ۱۳:۳۰ ظهر."
    ],
    "qc_anim": [
        "چک‌لیست ابعاد موبایل: خروجی حتماً ۹:۱۶ (۱۰۸۰×۱۹۲۰) با حاشیه امن ۱۵٪ بالا/پایین باشد تا زیرنویس کات نخورد.",
        "روانشناسی مخاطب ایرانی: استفاده از حس غرور فرهنگی، کنجکاوی و افشای حقایق کمتر شنیده‌شده تعامل را ۳ برابر می‌کند."
    ],
    "prompt_pro": [
        "الگوی پرامپت NotebookLM: تعیین لحن روایی سینمایی، جملات کوتاه ۳ تا ۵ ثانیه‌ای و تاکید بر داده‌های مستند تاریخی."
    ],
    "strategist": [
        "آپدیت استراتژی: کاور با کنتراست بالا و تیتر ۳ کلمه‌ای (مثلاً «راز واقعی کوروش؟») برای بیشترین کلیک."
    ],
    "quant": [
        "مدل احتمال رشد: انتشار ۶ ریلز در هفته با نرخ Share بالای ۳٪، احتمال رسیدن به ۱,۰۰۰ فالوئر در ۲۴ روز را به ۸۷٪ می‌رساند."
    ]
}

AGENT_PROFILES = [
    {
        "id": "live_reporter",
        "name": "راوی (گزارشگر لحظه‌ای)",
        "role": "گزارش زنده وضعیت تک‌تک اعضای اتاق در هر لحظه",
        "aiModel": "Gemini Helium",
        "isLiveReporter": True,
        "color": "#06b6d4",
        "hair": "#0f172a",
        "shirt": "#0e7490",
        "skin": "#f5cba7",
        "prop": "📡",
        "glasses": True,
        "sop": [
            "۱. رصد لحظه‌ای میز و تسک فعلی تمام اعضای اتاق.",
            "۲. ارائه گزارش فوری و دقیق هر زمان مالک بپرسد «الان افراد چیکار می‌کنند؟»."
        ],
        "autonomous_tasks": [
            "مرحله ۳ از ۳: پایش زنده کل اتاق و گزارش دقیق پیشرفت تولید ویدیوی «راز سازه‌های آبی شوشتر»"
        ],
        "outputs": [
            "گزارش زنده آماده است؛ در چت مستقیم از من بپرسید تا بگویم هر نفر الان مشغول چه کاری است."
        ],
        "requests": []
    },
    {
        "id": "hesam",
        "name": "حسام (اجرای فوری)",
        "role": "مجری فوری دستورات لحظه‌ای (بدون ثبت در تابلوی اهداف)",
        "aiModel": "Gemini Hydrogen",
        "isInstantExecutor": True,
        "color": "#ef4444",
        "hair": "#1e293b",
        "shirt": "#dc2626",
        "skin": "#f5cba7",
        "prop": "⚡",
        "glasses": False,
        "sop": [
            "۱. دریافت دستور فوری از مالک در هر لحظه.",
            "۲. اجرای آنی بدون قرار دادن در تابلوی اهداف و بدون معطلی.",
            "۳. تحویل فوری خروجی در همین گفتگو و صندوق پیام اتاق مدیریت."
        ],
        "autonomous_tasks": [
            "آماده‌باش کامل برای اجرای فوری هر دستور لحظه‌ای شما (بدون ثبت در تابلوی اهداف)"
        ],
        "outputs": [
            "آماده اجرای فوری هستم! هر دستوری بدهید همان لحظه انجام می‌دهم و خروجی را همین‌جا تحویل می‌دهم."
        ],
        "requests": []
    },
    {
        "id": "mohammad",
        "name": "محمد (فرمانده و رابط شما)",
        "role": "رابط مستقیم مالک · ابلاغ دستور ریلز فردا به کل تیم",
        "aiModel": "Gemini Hydrogen",
        "isCommander": True,
        "color": "#38bdf8",
        "hair": "#0f172a",
        "shirt": "#0369a1",
        "skin": "#f5cba7",
        "prop": "🎙️",
        "glasses": False,
        "sop": [
            "۱. دریافت مستقیم دستور شما درباره موضوع و هدف ریلز فردا.",
            "۲. تبدیل فوری دستور به وظایف مشخص برای رادار، اسپارک، پرامپت‌نویس، ناظر، پالس، اکو و کوانت.",
            "۳. ثبت هدف جدید روی تابلوی دیوار و پیگیری تا آماده شدن کامل ریلز."
        ],
        "autonomous_tasks": [
            "مرحله ۲ از ۲: دریافت دستورهای مالک و نظارت بر ساخت ریلز «راز سازه‌های آبی شوشتر» توسط کل تیم"
        ],
        "outputs": [
            "آماده دریافت دستور شما هستم! روی من بزنید و موضوع ریلز فردا را بگویید تا کل تیم روی آن قفل شوند."
        ],
        "requests": []
    },
    {
        "id": "deputy",
        "name": "آرش (مدیرعامل اجرایی)",
        "role": "مدیرعامل · تایید خودکار ۹۵٪ کارها",
        "aiModel": "Gemini Hydrogen",
        "isDeputy": True,
        "color": "#facc15",
        "hair": "#1f2937",
        "shirt": "#ca8a04",
        "skin": "#f5cba7",
        "prop": "👑",
        "glasses": True,
        "sop": [
            "۱. مدیریت کل اتاق و تایید خودکار تمام کارهای عادی و نیمه‌مهم بدون معطلی.",
            "۲. اطمینان از اینکه هیچ کارمندی حتی در زمان انتظار برای مالک اصلی بیکار نماند.",
            "۳. ارجاع فقط تصمیمات خیلی مهم (انتشار نهایی پیج جدید، تغییر حوزه یا استخدام) به میز مالک."
        ],
        "autonomous_tasks": [
            "تایید خودکار کارهای عادی تیم و نظارت بر هماهنگی پرامپت‌نویس و ناظر برای تحویل ویدیوی امشب"
        ],
        "outputs": [
            "تمام کارهای عادی تیم خودکار Allow شدند؛ تیم بدون توقف در حال تولید محتوای وایرال است."
        ],
        "requests": []
    },
    {
        "id": "competitor",
        "name": "رادار (Radar)",
        "role": "تحلیل پیج‌های رقیب تاریخ ایران",
        "aiModel": "Gemini Helium",
        "color": "#38bdf8",
        "hair": "#1e293b",
        "shirt": "#0284c7",
        "skin": "#f5cba7",
        "prop": "🔍",
        "glasses": True,
        "sop": [
            "۱. رصد پیج‌های موفق تاریخ ایران و جهان با نرخ ویو بالای ۲.۵ برابر فالوئر.",
            "۲. بررسی نام‌گذاری پیج و ساختار هوک ۳ ثانیه اول.",
            "۳. ارسال الگوهای پربازدید به اسپارک و پرامپت‌نویس."
        ],
        "autonomous_tasks": [
            "مرحله ۲ از ۳: الگوی هوک رقبای تاریخ ایران تحویل اسپارک شد؛ الان پیج‌های جدید این هفته را اسکن می‌کند"
        ],
        "outputs": [
            "نتیجه بررسی: پیج‌های تاریخ ایران با نام‌های کوتاه و هویت‌دار (مثل «تاریخ پنهان» یا «راوی تاریخ») ۳ برابر بیشتر سرچ و فالو می‌شوند."
        ],
        "requests": [
            {"text": "دسترسی به لیست پیج‌های رقیب تاریخ ایران برای استخراج آمار ریلزها؟", "important": False},
            {"text": "رقیب جدیدی با سبک انیمیشن تاریخ باستان پیدا شده؛ آنالیز کاملش را به استراتژی اضافه کنم؟ (تصمیم مهم)", "important": True},
            {"text": "بررسی الگوی هوک ۳ ثانیه‌ای ۵ پیج برتر فارسی و تطبیق با پیج خودمان تایید است؟ (تصمیم مهم)", "important": True}
        ]
    },
    {
        "id": "ideas",
        "name": "اسپارک (Spark)",
        "role": "ایده، قلاب و تحلیل ویدیوهای قبلی",
        "aiModel": "Gemini Hydrogen",
        "color": "#fbbf24",
        "hair": "#451a03",
        "shirt": "#d97706",
        "skin": "#f0b27a",
        "prop": "💡",
        "glasses": False,
        "sop": [
            "۱. تحلیل ویدیوهای قبلی پیج تاریخ ایران و پیدا کردن نقاط افت مخاطب.",
            "۲. طراحی ایده‌های جذاب با هدف رسیدن به ۱,۰۰۰ فالوئر در ماه اول.",
            "۳. هماهنگی با پرامپت‌نویس برای ساخت سناریوی NotebookLM."
        ],
        "autonomous_tasks": [
            "مرحله ۳ از ۳: قلاب ۳ ثانیه‌ای «راز سازه‌های آبی شوشتر» تحویل پرامپت‌نویس شد؛ الان سناریوی بعدی (ابن‌سینا) را می‌چیند"
        ],
        "outputs": [
            "حوزه تاریخ ایران پتانسیل ویوی بسیار بالایی دارد؛ به شرط تمرکز روی «داستان‌های کمتر شنیده‌شده + هوک ۳ ثانیه‌ای»."
        ],
        "requests": [
            {"text": "دسترسی به آمار ویدیوهای قبلی پیج تاریخ ایران برای تحلیل Retention؟", "important": False},
            {"text": "تایید تولید سناریوی «راز سیستم آبرسانی شوشتر» برای ریلز بعدی؟ (تصمیم مهم)", "important": True},
            {"text": "تایید تولید سناریوی «درمان بدون داروی ابن‌سینا» برای آخر هفته؟ (تصمیم مهم)", "important": True},
            {"text": "شروع سری جدید «معماهای ناگفته تخت جمشید» در ۳ قسمت تایید است؟ (تصمیم مهم)", "important": True}
        ]
    },
    {
        "id": "qc_anim",
        "name": "ناظر (Vision QC)",
        "role": "تحلیل انیمیشن، گفتار، روانشناسی و ابعاد",
        "aiModel": "Gemini Hydrogen",
        "color": "#ec4899",
        "hair": "#831843",
        "shirt": "#db2777",
        "skin": "#fad7a0",
        "prop": "👁️",
        "glasses": True,
        "sop": [
            "۱. بازبینی ۱۰ باره انیمیشن و گفتار هر ریلز قبل از انتشار (ریتم، لحن، وضوح صدا).",
            "۲. تحلیل روانشناسی مخاطب ایرانی (عقاید، احساسات، غرور فرهنگی و کنجکاوی).",
            "۳. کنترل ابعاد دقیق ۹:۱۶ (۱۰۸۰×۱۹۲۰) تا هیچ کادری هنگام آپلود کات یا برش نخورد."
        ],
        "autonomous_tasks": [
            "مرحله ۳ از ۳: ویدیوی «راز سازه‌های آبی شوشتر» از NotebookLM دریافت شد — کنترل ابعاد ۱۰۸۰×۱۹۲۰، انیمیشن و گفتار انجام شد"
        ],
        "outputs": [
            "چک نهایی انجام شد: ابعاد ۱۰۸۰×۱۹۲۰ بدون برش، زیرنویس در ناحیه امن و لحن گفتار با کنجکاوی مخاطب هماهنگ است."
        ],
        "requests": [
            {"text": "دسترسی به فایل ریلزها برای چک ۱۰باره انیمیشن، گفتار و ابعاد؟", "important": False},
            {"text": "تغییر فونت زیرنویس موبایل به سایز درشت‌تر در ناحیه امن تایید است؟ (تصمیم مهم)", "important": True},
            {"text": "اصلاح لحن گفتار بخش اول ریلز جدید برای کنجکاوی بیشتر اعمال شود؟ (تصمیم مهم)", "important": True}
        ]
    },
    {
        "id": "prompt_pro",
        "name": "پرامپت‌نویس (Prompt Pro)",
        "role": "پرامپت‌نویسی حرفه‌ای برای NotebookLM",
        "aiModel": "Gemini Hydrogen",
        "color": "#06b6d4",
        "hair": "#164e63",
        "shirt": "#0891b2",
        "skin": "#f5cba7",
        "prop": "✍️",
        "glasses": False,
        "sop": [
            "۱. دریافت منابع و مقالات معتبر تاریخی از پالس.",
            "۲. نگارش پرامپت دقیق برای NotebookLM جهت تولید ویدیوی ۶۰ ثانیه‌ای جذاب.",
            "۳. تنظیم دستورالعمل لحن، مکث‌ها و ساختار داستان برای بیشترین لایک و ویو."
        ],
        "autonomous_tasks": [
            "مرحله ۳ از ۳: پرامپت «راز سازه‌های آبی شوشتر» به NotebookLM ارسال شد و فایل ویدیوی نهایی با موفقیت دریافت گردید"
        ],
        "outputs": [
            "پرامپت اختصاصی NotebookLM آماده شد: ساختار ۳ ثانیه هوک + ۴۰ ثانیه روایت مستند + ۱۰ ثانیه جمع‌بندی شوکه‌کننده."
        ],
        "requests": [
            {"text": "دسترسی به منابع تاریخی برای تولید پرامپت جدید NotebookLM؟", "important": False}
        ]
    },
    {
        "id": "trends",
        "name": "پالس (Pulse)",
        "role": "مقالات معتبر، ساعت آپلود و ترفند ویو",
        "aiModel": "Gemini Helium",
        "color": "#a78bfa",
        "hair": "#312e81",
        "shirt": "#7c3aed",
        "skin": "#f5cba7",
        "prop": "📈",
        "glasses": True,
        "sop": [
            "۱. مطالعه مقالات معتبر تاریخی و الگوریتم جدید اینستاگرام.",
            "۲. کشف بهترین ساعت آپلود (۱۹:۳۰ تا ۲۱:۳۰ و ۱۲:۳۰ تا ۱۳:۳۰ به وقت ایران).",
            "۳. ارائه ترفندهای عملی برای گرفتن بیشترین ویو و ورود به اکسپلور."
        ],
        "autonomous_tasks": [
            "مرحله ۲ از ۳: مقالات معتبر شوشتر تحویل پرامپت‌نویس شد؛ الان بهترین ساعت آپلود (۲۰:۳۰) و ترفندهای ویو را چک می‌کند"
        ],
        "outputs": [
            "بهترین ساعت آپلود: ۱۹:۳۰ تا ۲۱:۳۰ شب. ترفند برتر: ایجاد لوپ پایانی + سوال چالشی در ۳ ثانیه آخر برای افزایش کامنت."
        ],
        "requests": [
            {"text": "اسکن مقالات معتبر جدید تاریخ ایران و الگوریتم اینستاگرام؟", "important": False}
        ]
    },
    {
        "id": "comments",
        "name": "اکو (Echo)",
        "role": "پاسخ کامنت‌ها و کپشن تعاملی",
        "aiModel": "Gemini Helium",
        "color": "#34d399",
        "hair": "#064e3b",
        "shirt": "#059669",
        "skin": "#fad7a0",
        "prop": "💬",
        "glasses": False,
        "sop": [
            "۱. مدیریت و پاسخ محترمانه به کامنت‌های تاریخی و بحث‌های مخاطبان.",
            "۲. نگارش کپشن کوتاه با سوال تاریخی برای افزایش تعامل."
        ],
        "autonomous_tasks": [
            "مرحله ۲ از ۲: کپشن و هشتگ‌های «راز سازه‌های آبی شوشتر» آماده شد؛ الان پاسخ کامنت‌های جدید پیج را پیش‌نویس می‌کند"
        ],
        "outputs": [
            "پاسخ به کامنت‌ها آماده شد + کپشن سوالی برای گرفتن کامنت بیشتر تنظیم گردید."
        ],
        "requests": [
            {"text": "دسترسی به پیش‌نویس کامنت‌ها برای دسته‌بندی؟", "important": False},
            {"text": "پین کردن سوال تاریخی زیر ریلز امشب برای دو برابر شدن کامنت‌ها تایید است؟ (تصمیم مهم)", "important": True},
            {"text": "ارسال پاسخ‌های آماده به کامنت‌های جدید زیر پست جشن تیرگان؟ (تصمیم مهم)", "important": True}
        ]
    },
    {
        "id": "quant",
        "name": "کوانت (آمار و احتمال)",
        "role": "تحلیلگر آمار، احتمال رشد و زمان‌بندی",
        "aiModel": "Gemini Hydrogen",
        "color": "#10b981",
        "hair": "#064e3b",
        "shirt": "#047857",
        "skin": "#f5cba7",
        "prop": "📊",
        "glasses": True,
        "sop": [
            "۱. محاسبه احتمال وایرال شدن هر ایده قبل از تولید بر اساس داده‌های رقبا.",
            "۲. پیش‌بینی زمان رسیدن به ۱,۰۰۰ فالوئر و ۳۰,۰۰۰ ویو با مدل رشد نمایی.",
            "۳. تعیین دقیق بهترین ساعت آپلود (احتمال ورود به اکسپلور) و الگوی انتشار."
        ],
        "autonomous_tasks": [
            "مرحله ۲ از ۲: احتمال وایرال شدن «شوشتر» ۹۴٪ ثبت شد؛ الان منحنی رشد تا ۱,۰۰۰ فالوئر را آپدیت می‌کند"
        ],
        "outputs": [
            "پیش‌بینی آماری: با انتشار منظم ساعت ۲۰:۳۰ و حفظ Retention بالای ۶۵٪، در روز ۲۲ به ۱,۰۰۰ فالوئر و در هفته ششم به ۳۰,۰۰۰ ویو می‌رسیم."
        ],
        "requests": []
    },
    {
        "id": "strategist",
        "name": "هدف‌گذار (Goal & Director)",
        "role": "هدف‌گذاری روی دیوار و هماهنگی کل تیم",
        "aiModel": "Gemini Hydrogen",
        "color": "#fb923c",
        "hair": "#1f2937",
        "shirt": "#ea580c",
        "skin": "#f5cba7",
        "prop": "🎯",
        "glasses": False,
        "sop": [
            "۱. تعیین اهداف منطقی کوتاه‌مدت، بلندمدت و روزانه و نصب روی تابلوی دیوار.",
            "۲. پایش حرکت کل تیم به سمت هدف ماه اول (۱,۰۰۰ فالوئر) و ماه دوم (۳۰,۰۰۰ ویو).",
            "۳. تست کاور و کنترل کیفیت نهایی قبل از انتشار."
        ],
        "autonomous_tasks": [
            "مرحله ۲ از ۲: هدف «شوشتر» روی دیوار ثبت شد؛ کاور طلایی با تیتر ۳ کلمه‌ای آماده تست است"
        ],
        "outputs": [
            "هدف روی دیوار ثبت شد: ماه اول ۱,۰۰۰ فالوئر | ماه دوم ۳۰,۰۰۰ ویو. کل تیم روی این هدف متمرکز است."
        ],
        "requests": [
            {"text": "تایید نهایی زمان‌بندی انتشار ریلز جدید برای ساعت ۲۰:۳۰ امشب؟ (تصمیم مهم)", "important": True},
            {"text": "انتخاب کاور طلایی با تیتر ۳ کلمه‌ای برای تست نرخ کلیک (CTR) تایید است؟ (تصمیم مهم)", "important": True},
            {"text": "به‌روزرسانی هدف هفتگی روی تابلوی دیوار به ۲,۵۰۰ ویو در روز؟ (تصمیم مهم)", "important": True}
        ]
    }
]

HIREABLE_SPECIALISTS = [
    {
        "id": "seo_scout",
        "name": "سئوبین (SEO)",
        "role": "متخصص سئو و سرچ اینستاگرام",
        "color": "#2dd4bf",
        "hair": "#134e4a",
        "shirt": "#0d9488",
        "skin": "#f5cba7",
        "prop": "🔎",
        "glasses": True,
        "hiredBy": "پالس و اکو",
        "proposalText": "پالس و اکو پیشنهاد می‌دهند برای گرفتن ویو از سرچ اینستاگرام، یک نیروی متخصص «سئوبین (SEO)» استخدام شود.",
        "sop": ["۱. استخراج کلمات کلیدی سرچ تاریخ ایران و بهینه‌سازی کپشن و هشتگ."],
        "autonomous_tasks": ["بهینه‌سازی سئوی کپشن و هشتگ‌های تاریخ ایران"],
        "outputs": ["کلمات کلیدی سئو شده تاریخ ایران آماده شدند (+۳۵٪ ورودی سرچ)."],
        "requests": [{"text": "تایید اعمال هشتگ‌های جدید روی پست؟ (تصمیم مهم)", "important": True}]
    },
    {
        "id": "dm_closer",
        "name": "نوا (Nova DM)",
        "role": "مدیریت دایرکت و تبدیل مخاطب",
        "color": "#f472b6",
        "hair": "#500724",
        "shirt": "#db2777",
        "skin": "#fad7a0",
        "prop": "📩",
        "glasses": False,
        "hiredBy": "اکو",
        "proposalText": "اکو پیشنهاد می‌دهد برای پاسخ سریع به دایرکت‌ها، یک دستیار «نوا (Nova DM)» استخدام شود.",
        "sop": ["۱. پاسخ‌گویی به دایرکت‌ها و تبدیل سوالات مخاطبان به ایده ویدیو."],
        "autonomous_tasks": ["دسته‌بندی پیام‌های دایرکت و ارسال سوژه‌ها به اسپارک"],
        "outputs": ["دایرکت‌ها بررسی شدند و ۲ سوژه جذاب تاریخی استخراج گردید."],
        "requests": [{"text": "اجازه ارسال پیام راهنما به فالوئرهای جدید؟ (تصمیم مهم)", "important": True}]
    },
    {
        "id": "motion_pro",
        "name": "موشن (Motion)",
        "role": "متخصص زیرنویس پویا و ساونداِفکت",
        "color": "#60a5fa",
        "hair": "#1e3a8a",
        "shirt": "#2563eb",
        "skin": "#edbb99",
        "prop": "✨",
        "glasses": False,
        "hiredBy": "ناظر و پرامپت‌نویس",
        "proposalText": "ناظر (Vision QC) پیشنهاد می‌دهد برای خرد کردن کار تدوین، کار زیرنویس پویا و افکت صدا به یک متخصص جدید «موشن (Motion)» تفویض شود.",
        "sop": ["۱. ساخت زیرنویس تک‌خطی کوبنده و لایه‌گذاری ساونداِفکت روی ریلزها."],
        "autonomous_tasks": ["طراحی زیرنویس طلایی/نارنجی و افکت صوتی ۳ ثانیه اول"],
        "outputs": ["زیرنویس پویا و ساونداِفکت با حاشیه امن موبایل آماده شد."],
        "requests": [{"text": "تایید قالب جدید زیرنویس متحرک؟ (تصمیم مهم)", "important": True}]
    },
    {
        "id": "hook_lab",
        "name": "هوک‌لب (HookLab)",
        "role": "متخصص قلاب ۳ ثانیه اول",
        "color": "#f97316",
        "hair": "#431407",
        "shirt": "#ea580c",
        "skin": "#f5cba7",
        "prop": "🪝",
        "glasses": False,
        "hiredBy": "اسپارک",
        "proposalText": "اسپارک پیشنهاد می‌دهد برای بالا بردن Retention، طراحی ۳ ثانیه اول ویدیوها به یک متخصص «هوک‌لب (HookLab)» تفویض شود.",
        "sop": ["۱. نوشتن ۳ مدل قلاب ۳ ثانیه‌ای بدون مقدمه برای هر ریلز."],
        "autonomous_tasks": ["تست و طراحی قلاب‌های ۳ ثانیه‌ای بر اساس الگوی @ajabnameh"],
        "outputs": ["۳ قلاب کوبنده برای ریلز فردا آماده و به پرامپت‌نویس تحویل شد."],
        "requests": [{"text": "انتخاب قلاب برتر برای ریلز فردا؟ (تصمیم مهم)", "important": True}]
    }
]

STATE_LOCK = threading.Lock()


def now_str():
    return datetime.now().strftime("%H:%M:%S")


def get_rank(level):
    rank_name = RANKS[0][1]
    for min_lv, title in RANKS:
        if level >= min_lv:
            rank_name = title
    return rank_name


def grant_xp_locked(agent, amount, reason=None):
    agent["xp"] = agent.get("xp", 0) + amount
    xp_to_next = agent.get("xpToNext", 100)
    while agent["xp"] >= xp_to_next:
        agent["xp"] -= xp_to_next
        agent["level"] = agent.get("level", 1) + 1
        xp_to_next = int(round(xp_to_next * 1.35))
        agent["xpToNext"] = xp_to_next
        agent["rank"] = get_rank(agent["level"])
        lesson = f"تجربه سطح {agent['level']}: ارتقای دقت تحلیل برای پیج تاریخ ایران."
        lessons = agent.setdefault("learnedLessons", [])
        if lesson not in lessons:
            lessons.insert(0, lesson)
            agent["learnedLessons"] = lessons[:6]
        add_log_locked(f"⭐ {agent['name']} به سطح {agent['level']} ({agent['rank']}) ارتقا یافت!", "allow")
    if reason:
        lessons = agent.setdefault("learnedLessons", [])
        if reason not in lessons:
            lessons.insert(0, reason)
            agent["learnedLessons"] = lessons[:6]


def build_fresh_state():
    agents = []
    for p in AGENT_PROFILES:
        is_qc = p["id"] == "qc_anim"
        agents.append({
            **p,
            "status": "requesting" if is_qc else "working",
            "pendingRequest": "🎬 تایید تدوین ۹:۱۶ (بدون برش چپ و راست): اجازه تبدیل ویدیوی «راز سازه‌های آبی شوشتر» با حالت blur-bg و حذف واترمارک؟" if is_qc else None,
            "pendingHire": None,
            "approvedCount": 0,
            "autoApprovedByDeputy": 0,
            "completedCycles": 1,
            "level": 1,
            "xp": 30,
            "xpToNext": 100,
            "rank": get_rank(1),
            "learnedLessons": ["متمرکز روی پیج تاریخ ایران + NotebookLM و رسیدن به اهداف دیوار."],
            "currentTask": p["autonomous_tasks"][0],
            "sampleOutput": p["outputs"][0],
            "lastUpdated": now_str()
        })

    state = {
        "schemaVersion": 5,
        "pageNiche": "رازهای پنهان تاریخ و تمدن ایران (سبک معمایی + NotebookLM)",
        "goals": DEFAULT_GOALS,
        "teamMessages": [
            {
                "id": "m1",
                "time": now_str(),
                "from": "🔍 رادار ← 💡 اسپارک",
                "toTeam": True,
                "text": "بررسی پیج تاریخ شگفت‌انگیز ایران انجام شد: ریلز «جشن تیرگان» برای ساعت ۲۱:۰۰ زمان‌بندی شده. رقبای سبک @ajabnameh با قلاب ۳ ثانیه‌ای بدون مقدمه بیشترین Save را گرفته‌اند."
            },
            {
                "id": "m2",
                "time": now_str(),
                "from": "👁️ ناظر (Vision QC) ← ✍️ پرامپت‌نویس",
                "toTeam": True,
                "text": "حواستان به ابعاد ۱۰۸۰×۱۹۲۰ و زیرنویس در ناحیه امن باشد تا هنگام آپلود در اینستاگرام کات نخورد."
            },
            {
                "id": "m3",
                "time": now_str(),
                "from": "👑 آرش (مدیرعامل) ← 🏆 شما (مالک)",
                "toTeam": False,
                "text": "سلام رئیس! تمام تیم در حال بررسی پیج و گفتگو با هم هستند. کارهای عادی را من خودکار Allow می‌کنم؛ ۳ موضوع پربازدید برای ریلز فردا را در صف تایید گذاشتم تا هر کدام را می‌پسندید انتخاب کنید. همین‌جا هم می‌توانید مستقیم به ما پیام بدهید."
            }
        ],
        "reelOutputs": [
            {
                "id": "out_shushtar_active",
                "title": "راز سازه‌های آبی شوشتر (توربین دو هزار ساله)",
                "slot": "۲۰:۳۰ امشب",
                "status": "ویدیو در NotebookLM ساخته و دانلود شد ✓",
                "fileName": "2026-12-31_shushtar_water_system.mp4",
                "specs": "1080×1920 (9:16) · ۶۰ ثانیه · تایید ناظر و سئو",
                "summary": "قلاب ۳ ثانیه‌ای: فکر کن دو هزار سال پیش بدون برق، یه شهر رو با آب خنک می‌کردن و برق‌آبی می‌ساختن!",
                "caption": "فکر کن دو هزار سال پیش بدون برق، یه شهر رو با آب خنک می‌کردن و برق‌آبی می‌ساختن!\n\nنظر شما درباره این شاهکار تاریخ ایران چیه؟ 👇\n\n#تاریخ_ایران #شوشتر #ایران_باستان #مهندسی_باستان"
            }
        ],
        "reelPipeline": {
            "stage": "handoff_complete",
            "selectedIdea": {
                "id": "idea_shushtar",
                "title": "راز سازه‌های آبی شوشتر (توربین دو هزار ساله)",
                "hook": "فکر کن دو هزار سال پیش بدون برق، یه شهر رو با آب خنک می‌کردن و برق‌آبی می‌ساختن!",
                "viralScore": "۹۴٪ احتمال وایرال (Share بالا)",
                "bestHour": "۲۰:۳۰ امشب"
            },
            "handoffHistory": [
                "۱. ✅ موضوع «راز سازه‌های آبی شوشتر» انتخاب و نهایی شد.",
                "۲. ✍️ پرامپت‌نویس: پرامپت NotebookLM ساخته شد و به تولید ویدیو تحویل گردید.",
                "۳. 👁️ ناظر (Vision QC): ابعاد ۱۰۸۰×۱۹۲۰، حاشیه امن زیرنویس و لحن روانشناسی تایید شد.",
                "۴. 🔎 سئو: کلمات کلیدی و هشتگ‌های تاریخ ایران اضافه شد.",
                "۵. 📊 کوانت: ساعت طلایی ۲۰:۳۰ با ۹۴٪ احتمال وایرال ثبت گردید."
            ],
            "ideaOptions": [
                {
                    "id": "idea_shushtar",
                    "title": "راز سازه‌های آبی شوشتر (توربین دو هزار ساله)",
                    "hook": "فکر کن دو هزار سال پیش بدون برق، یه شهر رو با آب خنک می‌کردن و برق‌آبی می‌ساختن!",
                    "viralScore": "۹۴٪ احتمال وایرال (Share بالا)",
                    "bestHour": "۲۰:۳۰ امشب"
                },
                {
                    "id": "idea_ibnsina",
                    "title": "حقه روانی ابن‌سینا برای درمان بیماریِ بدون دارو",
                    "hook": "یه شاهزاده فقط با یه جمله ابن‌سینا حالش خوب شد؛ ماجرا چی بود؟",
                    "viralScore": "۹۱٪ احتمال وایرال (Retention بالا)",
                    "bestHour": "۲۱:۰۰ فردا"
                },
                {
                    "id": "idea_qanat",
                    "title": "مهندسی غیرممکن قنات (چطور وسط کویر رودخانه ساختند؟)",
                    "hook": "چطور ۵۰ کیلومتر زیرِ زمین رو بدون جی‌پی‌اس طوری کَندَن که یک میلی‌متر هم خطا نداشت؟",
                    "viralScore": "۸۹٪ احتمال وایرال (Save بالا)",
                    "bestHour": "۲۰:۳۰ پس‌فردا"
                }
            ]
        },
        "launchBlueprint": {
            "chosenNiche": "رازهای پنهان تاریخ ایران + روانشناسی قدرت (ترکیب تاریخ، معما و روایت سینمایی)",
            "whyViral": "تاریخِ خالی ویو محدودتری دارد، اما ترکیب «راز پنهان + روایت معمایی + روانشناسی» نرخ Share و Save را تا ۳.۵ برابر بالا می‌برد.",
            "testedNames": [
                {"handle": "@raz.tarikh.ir", "title": "رازِ تاریخ", "score": "۹۶/۱۰۰ (کوتاه، سرچ‌پذیر، مرموز)"},
                {"handle": "@tarikh.penhan", "title": "تاریخِ پنهان", "score": "۹۱/۱۰۰"},
                {"handle": "@ravi.iran", "title": "راوی ایران", "score": "۸۸/۱۰۰"}
            ],
            "bioDraft": "🏛️ ناگفته‌هایی که در کتاب تاریخ نخواندید\n🎬 روایت‌های مستند ۶۰ ثانیه‌ای با هوش مصنوعی\n👇 راز اول رو از پین‌شده ببین",
            "profileConcept": "لوگوی مینیمال طلایی و سرمه‌ای (نشان شیروخورشید یا ستون تخت جمشید مدرن با نورپردازی سینمایی)",
            "starterPack": [
                "ریلز ۱: «تمدنی که ۳۰۰۰ سال پیش اولین سیستم آبرسانی هوشمند جهان را ساخت!» (هوک ۳ ثانیه‌ای)",
                "ریلز ۲: «چرا کوروش کبیر قانونی نوشت که هنوز در سازمان ملل نگهداری می‌شود؟»",
                "ریلز ۳: «اشتباه تاریخی که سرنوشت یک امپراتوری را در یک شب تغییر داد!»"
            ],
            "pageSetupApproved": False
        },
        "autoSimulate": True,
        "offlineCycles": 0,
        "deputyAutoCount": 0,
        "lastMentorVisit": "به‌روزرسانی‌شده",
        "mentorVisitsCount": 1,
        "agents": agents,
        "logs": [
            {
                "time": now_str(),
                "type": "info",
                "text": "میز مدیرعامل و میز مالک نصب شد؛ شورای مدیران بهترین زمینه وایرال و پکیج ساخت پیج را آماده کرد."
            }
        ]
    }
    save_state(state)
    return state


def load_or_init_state():
    if STATE_FILE.exists():
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
            if "agents" in data and len(data["agents"]) >= 6:
                profile_models = {p["id"]: p.get("aiModel", "Gemini Helium") for p in AGENT_PROFILES}
                existing_ids = {a["id"] for a in data["agents"]}
                if "mohammad" not in existing_ids:
                    moh_profile = next(p for p in AGENT_PROFILES if p["id"] == "mohammad")
                    data["agents"].insert(0, {
                        **moh_profile,
                        "status": "working",
                        "pendingRequest": None,
                        "pendingHire": None,
                        "approvedCount": 0,
                        "autoApprovedByDeputy": 0,
                        "completedCycles": 1,
                        "level": 1,
                        "xp": 35,
                        "xpToNext": 100,
                        "rank": get_rank(1),
                        "learnedLessons": ["رابط مستقیم شما برای تعیین موضوع ریلز فردا و هدایت کل تیم."],
                        "currentTask": moh_profile["autonomous_tasks"][0],
                        "sampleOutput": moh_profile["outputs"][0],
                        "lastUpdated": now_str()
                    })
                if "live_reporter" not in existing_ids:
                    rep_profile = next(p for p in AGENT_PROFILES if p["id"] == "live_reporter")
                    data["agents"].insert(0, {
                        **rep_profile,
                        "status": "working",
                        "pendingRequest": None,
                        "pendingHire": None,
                        "approvedCount": 0,
                        "autoApprovedByDeputy": 0,
                        "completedCycles": 1,
                        "level": 1,
                        "xp": 35,
                        "xpToNext": 100,
                        "rank": get_rank(1),
                        "learnedLessons": ["گزارش‌گیری زنده از وضعیت لحظه‌ای تمام اعضای اتاق."],
                        "currentTask": rep_profile["autonomous_tasks"][0],
                        "sampleOutput": rep_profile["outputs"][0],
                        "lastUpdated": now_str()
                    })
                if "hesam" not in existing_ids:
                    hesam_profile = next(p for p in AGENT_PROFILES if p["id"] == "hesam")
                    data["agents"].insert(0, {
                        **hesam_profile,
                        "status": "working",
                        "pendingRequest": None,
                        "pendingHire": None,
                        "approvedCount": 0,
                        "autoApprovedByDeputy": 0,
                        "completedCycles": 1,
                        "level": 1,
                        "xp": 35,
                        "xpToNext": 100,
                        "rank": get_rank(1),
                        "learnedLessons": ["اجرای فوری دستورات مالک بدون ثبت در تابلوی اهداف."],
                        "currentTask": hesam_profile["autonomous_tasks"][0],
                        "sampleOutput": hesam_profile["outputs"][0],
                        "lastUpdated": now_str()
                    })
                for a in data["agents"]:
                    a.setdefault("aiModel", profile_models.get(a["id"], "Gemini Helium"))
                    a.setdefault("chatHistory", [
                        {
                            "sender": "agent",
                            "time": now_str(),
                            "text": f"سلام! من {a['name']} هستم ({a['role']}) و با مدل {a['aiModel']} کار می‌کنم. هر سوال یا دستوری دارید مستقیم به من بگویید."
                        }
                    ])
                # Non-destructive migration: NEVER reset existing agents' level or XP!
                data.setdefault("teamMessages", [
                    {
                        "id": "m_boot",
                        "time": now_str(),
                        "from": "👑 آرش (مدیرعامل) ← 🏆 شما (مالک)",
                        "toTeam": False,
                        "text": "صندوق پیام‌های تیم فعال شد! تمام گفتگوها، ایده‌ها و خروجی‌های تیم از این پس همین‌جا برایتان ارسال می‌شود."
                    }
                ])
                data["schemaVersion"] = 13
                # Sync exact step-by-step currentTask and put Vision QC in requesting state inside 3D Room
                profile_map = {p["id"]: p for p in AGENT_PROFILES}
                for a in data["agents"]:
                    if a["id"] in profile_map:
                        a["autonomous_tasks"] = profile_map[a["id"]]["autonomous_tasks"]
                        a["currentTask"] = a["autonomous_tasks"][0]
                    if a["id"] == "qc_anim":
                        a["status"] = "requesting"
                        a["pendingRequest"] = "🎬 تایید تدوین ۹:۱۶ (بدون برش چپ و راست): اجازه تبدیل ویدیوی «راز سازه‌های آبی شوشتر» با حالت blur-bg و حذف واترمارک؟"
                # Ensure Arash never loops and deduplicate reelOutputs by title
                if data.get("reelPipeline", {}).get("stage") == "awaiting_user_choice":
                    data["reelPipeline"]["stage"] = "handoff_complete"
                    chosen = data["reelPipeline"]["ideaOptions"][0]
                    data["reelPipeline"]["selectedIdea"] = chosen
                    data["reelPipeline"]["handoffHistory"] = [
                        f"۱. ✅ موضوع «{chosen['title']}» نهایی و به پرامپت‌نویس تحویل شد.",
                        "۲. ✍️ پرامپت‌نویس: پرامپت NotebookLM آماده و ارسال شد.",
                        "۳. 👁️ ناظر (Vision QC) و 🔎 سئو تایید شدند."
                    ]
                seen_titles = set()
                unique_outs = []
                for o in data.get("reelOutputs", []):
                    t = o.get("title")
                    if o.get("id") == "out_shushtar_active":
                        o["fileName"] = "2026-12-31_shushtar_water_system.mp4"
                        o["status"] = "ویدیو در NotebookLM ساخته و دانلود شد ✓"
                    if t not in seen_titles:
                        seen_titles.add(t)
                        unique_outs.append(o)
                data["reelOutputs"] = unique_outs
                for a in data["agents"]:
                    if a.get("isDeputy") or a["id"] == "deputy":
                        a["status"] = "working"
                        a["pendingRequest"] = None
                return data
                data["launchBlueprint"] = {
                    "chosenNiche": "پیج فعال شما: تاریخ شگفت‌انگیز ایران (ساخته‌شده با پروفایل و برند گاید آماده)",
                    "whyViral": "تمام فعالیت‌ها، ریلزها، پرامپت‌ها و آمارگیری مستقیماً روی همین پیج فعلی اجرا می‌شود و نیازی به ساخت پیج جدید نیست.",
                    "testedNames": [
                        {"handle": "پیج فعلی شما", "title": "تاریخ شگفت‌انگیز ایران", "score": "فعال و متصل ✓"}
                    ],
                    "bioDraft": "هویت، پروفایل و برند گاید پیج از قبل تنظیم شده است (brand_guide.md).",
                    "profileConcept": "پروفایل فعلی پیج تاییدشده و ثابت است.",
                    "starterPack": [
                        "ریلز زمان‌بندی‌شده: جشن تیرگان (ساعت ۲۱:۰۰)",
                        "صف تولید بعدی: سازه‌های آبی شوشتر · حقه روانی ابن‌سینا · مهندسی قنات"
                    ],
                    "pageSetupApproved": True
                }
                return data
        except Exception:
            pass
    return build_fresh_state()


def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)


STATE = load_or_init_state()


def add_log_locked(text, log_type="info"):
    STATE["logs"].insert(0, {"time": now_str(), "type": log_type, "text": text})
    STATE["logs"] = STATE["logs"][:40]


def add_message_locked(sender, text, to_team=False):
    msgs = STATE.setdefault("teamMessages", [])
    msgs.insert(0, {
        "id": f"m_{int(time.time() * 1000)}_{random.randint(10, 99)}",
        "time": now_str(),
        "from": sender,
        "toTeam": to_team,
        "text": text
    })
    STATE["teamMessages"] = msgs[:35]


def generate_agent_reply(agent, user_text):
    """Calls Gemini API if GEMINI_API_KEY is set; otherwise uses smart intent-aware Persian conversation."""
    api_key = STATE.get("geminiApiKey") or os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    model_name = agent.get("aiModel", "Gemini Helium")
    api_model = "gemini-2.5-pro" if "Hydrogen" in model_name else "gemini-2.5-flash"

    if api_key:
        try:
            history_lines = "\n".join(
                f"{'مدیر' if m['sender']=='user' else agent['name']}: {m['text']}"
                for m in (agent.get("chatHistory") or [])[-6:]
            )
            system_prompt = (
                f"تو {agent['name']} هستی؛ نقش تو: {agent['role']}. "
                f"روی پیج اینستاگرام «تاریخ شگفت‌انگیز ایران» با NotebookLM و الگوی @ajabnameh کار می‌کنی. "
                f"وظایف تو: {' '.join(agent.get('sop', []))}. "
                f"هدف فعلی پیج: {STATE.get('goals', {}).get('daily', '')}. "
                f"خیلی طبیعی، باهوش، کوتاه، حرفه‌ای و دقیقاً متناسب با سوال مدیر به فارسی پاسخ بده و هرگز جمله تکراری نگو.\n"
                f"تاریخچه اخیر گفتگو:\n{history_lines}"
            )
            payload = json.dumps({
                "contents": [{"parts": [{"text": f"{system_prompt}\n\nپیام جدید مدیر: {user_text}"}]}]
            }).encode("utf-8")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{api_model}:generateContent?key={api_key}"
            req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=12) as resp:
                res_data = json.loads(resp.read().decode("utf-8"))
                text = res_data["candidates"][0]["content"]["parts"][0]["text"].strip()
                if text:
                    return text
        except Exception:
            pass

    # Smart intent-aware conversational engine (varied, contextual, never canned)
    q = user_text.strip()
    goals = STATE.get("goals", {})
    lv = agent.get("level", 1)
    cyc = agent.get("completedCycles", 1)
    learned = (agent.get("learnedLessons") or ["تحلیل داده‌های پیج"])[0]
    out = agent.get("sampleOutput", "")

    if any(w in q for w in ("سلام", "چطوری", "خوبی", "چخبر")):
        return (
            f"سلام رئیس! عالی‌ام، الان با {model_name} (سطح {lv}) مشغول «{agent['currentTask']}» هستم. "
            f"هر سوالی درباره {agent['role']} دارید یا دستوری برای ریلز امشب هست بفرمایید."
        )
    if any(w in q for w in ("چیکار", "وضعیت", "گزارش", "کجایی", "الان")):
        return (
            f"الان در چرخه {cyc} هستم و روی «{agent['currentTask']}» کار می‌کنم. "
            f"آخرین نتیجه‌ام این بوده: {out}"
        )
    if any(w in q for w in ("ایده", "موضوع", "ریلز", "پیشنهاد", "چی بسازیم")):
        return (
            f"از زاویه تخصص من ({agent['role']})، برای هدف «{goals.get('daily', 'رشد پیج')}» "
            f"بهترین کار تمرکز روی قلاب ۳ ثانیه‌ای بدون مقدمه است. پیشنهاد فعلی من: {out}"
        )
    if any(w in q for w in ("ساعت", "زمان", "آپلود", "کی بذاریم", "ویو", "الگوریتم")):
        return (
            "بر اساس تحلیل الگوریتم ریلز برای مخاطب ایرانی، بهترین ساعت انتشار ۲۰:۳۰ تا ۲۱:۰۰ شب (پنجشنبه ۲۱:۰۰) است؛ "
            "اگر ۳ ثانیه اول لوپ کنجکاوی داشته باشد، شانس ورود به اکسپلور بالای ۸۵٪ می‌شود."
        )
    if any(w in q for w in ("پرامپت", "نوتبوک", "notebook", "متن")):
        return (
            "برای NotebookLM باید متن فارسی کاملاً اعراب‌گذاری‌شده، بدون حروف انگلیسی و با شروع مستقیم وسط داستان (بدون سلام) بدهیم "
            "تا خروجی ۶۰ ثانیه‌ای زنده و بدون خطای تلفظ بدهد."
        )
    if any(w in q for w in ("ابعاد", "انیمیشن", "کاور", "ادیت", "تدوین", "صدا")):
        return (
            "خروجی حتماً باید ۱۰۸۰×۱۹۲۰ (نسبت ۹:۱۶) با حاشیه امن ۱۵٪ بالا و پایین باشد تا زیرنویس هنگام آپلود کات نخورد. "
            f"تجربه اخیر من: {learned}"
        )

    return (
        f"گرفتم! درباره «{user_text}» از نگاه {agent['role']} بررسی کردم: "
        f"با تکیه بر تجربه «{learned}» این مورد را روی خروجی بعدی اعمال می‌کنم. "
        f"نتیجه فعلی‌ام تا این لحظه: {out}"
    )


def autonomous_worker_loop():
    """Runs 24/7 in background at max turbo speed: Deputy handles routine requests, only important ones go to Manager."""
    while True:
        time.sleep(0.9)
        with STATE_LOCK:
            if not STATE.get("autoSimulate", True):
                continue

            STATE["offlineCycles"] = STATE.get("offlineCycles", 0) + 1
            # Every agent keeps working nonstop, even while their hand is raised for an important decision!
            all_workers = [a for a in STATE["agents"] if not a.get("isDeputy")]

            if all_workers:
                for agent in random.sample(all_workers, min(4, len(all_workers))):
                    agent["completedCycles"] = agent.get("completedCycles", 0) + 1
                    agent["currentTask"] = random.choice(agent["autonomous_tasks"])
                    agent["sampleOutput"] = random.choice(agent["outputs"])
                    agent["lastUpdated"] = now_str()
                    grant_xp_locked(agent, 15)

                # Post inter-agent / manager communication to the Team Inbox
                agent = all_workers[0]
                peer = random.choice([a for a in STATE["agents"] if a["id"] != agent["id"]])
                if random.random() < 0.55:
                    add_message_locked(
                        f"{agent['prop']} {agent['name']} ← {peer['prop']} {peer['name']}",
                        f"{agent['sampleOutput']}",
                        to_team=True
                    )

                reqs = agent.get("requests") or []
                waiting_count = sum(1 for a in STATE["agents"] if a["status"] == "requesting")

                if agent["status"] == "working" and reqs and random.random() < 0.5:
                    granted = set(agent.get("grantedPermissions", []))
                    ungranted_reqs = [
                        r for r in reqs
                        if (r["text"] if isinstance(r, dict) else r) not in granted
                    ]
                    if not ungranted_reqs:
                        continue
                    req_obj = random.choice(ungranted_reqs)
                    base_text = req_obj["text"] if isinstance(req_obj, dict) else req_obj
                    is_important = req_obj.get("important", False) if isinstance(req_obj, dict) else False
                    detail_ctx = (
                        f"📌 شرح کامل: {base_text} | "
                        f"🎯 هدف فعلی: «{STATE.get('goals', {}).get('daily', 'رشد پیج تاریخ ایران')}» | "
                        f"✅ اقدام پس از تایید: اجرا روی خروجی بعدی پیج و ثبت همیشگی این مجوز."
                    )
                    agent["lastAskedKey"] = base_text

                    if not is_important:
                        # Deputy Manager (آرش) auto-approves routine requests!
                        STATE["deputyAutoCount"] = STATE.get("deputyAutoCount", 0) + 1
                        agent["approvedCount"] = agent.get("approvedCount", 0) + 1
                        grant_xp_locked(agent, 15)
                        deputy = next((a for a in STATE["agents"] if a.get("isDeputy")), None)
                        if deputy:
                            deputy["completedCycles"] = deputy.get("completedCycles", 0) + 1
                            deputy["sampleOutput"] = f"تایید خودکار کار عادی برای {agent['name']}: «{req_text}»"
                            deputy["lastUpdated"] = now_str()
                        add_log_locked(
                            f"👔 جانشین مدیر دسترسی عادی {agent['name']} را خودکار تایید کرد.",
                            "allow"
                        )
                    elif waiting_count < 3:
                        # Only important decisions go to the Main Manager!
                        agent["status"] = "requesting"
                        agent["pendingHire"] = None
                        agent["pendingRequest"] = detail_ctx
                        add_log_locked(
                            f"⭐ موضوع مهم جدید از {agent['name']} با شرح کامل به مدیر اصلی ارجاع شد.",
                            "ask"
                        )

            save_state(STATE)


class StudioHandler(BaseHTTPRequestHandler):
    def log_message(self, format, *args):
        pass

    def _send_json(self, payload, status=200):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self):
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length) if length > 0 else b"{}"
        return json.loads(raw.decode("utf-8"))

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/state":
            with STATE_LOCK:
                self._send_json(STATE)
            return

        if parsed.path.startswith("/media/"):
            fname = Path(parsed.path.replace("/media/", "")).name
            candidates = [
                Path(r"D:\ig_automation\ready") / fname,
                Path(r"C:\Users\RP Laptop\Downloads\gemini-notebook") / fname
            ]
            media_path = next((p for p in candidates if p.is_file()), None)
            if media_path:
                data = media_path.read_bytes()
                self.send_response(200)
                self.send_header("Content-Type", "video/mp4")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            self.send_error(404, "Media not found on cloud host")
            return

        rel = parsed.path.lstrip("/") or "index.html"
        target = (BASE_DIR / rel).resolve()
        if not str(target).startswith(str(BASE_DIR)) or not target.is_file():
            self.send_error(404, "Not Found")
            return

        mime, _ = mimetypes.guess_type(str(target))
        data = target.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", f"{mime or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def do_POST(self):
        parsed = urlparse(self.path)
        data = self._read_json()

        with STATE_LOCK:
            if parsed.path == "/api/trigger":
                agent_id = data.get("agentId")
                candidates = [
                    a for a in STATE["agents"]
                    if a["status"] == "working" and not a.get("isDeputy") and (not agent_id or a["id"] == agent_id)
                ]
                if candidates:
                    chosen = random.choice(candidates)
                    reqs = chosen.get("requests") or [{"text": "تایید تصمیم مهم برای انتشار ریلز؟ (تصمیم مهم)", "important": True}]
                    important_reqs = [r for r in reqs if isinstance(r, dict) and r.get("important")] or reqs
                    pick = random.choice(important_reqs)
                    chosen["status"] = "requesting"
                    chosen["pendingRequest"] = pick["text"] if isinstance(pick, dict) else pick
                    chosen["lastUpdated"] = now_str()
                    add_log_locked(f"⭐ تصمیم مهم از {chosen['name']} منتظر Allow شماست.", "ask")
                    save_state(STATE)
                self._send_json(STATE)
                return

            if parsed.path == "/api/propose-hire":
                existing_ids = {a["id"] for a in STATE["agents"]}
                already_proposed = {a.get("pendingHire", {}).get("id") for a in STATE["agents"] if a.get("pendingHire")}
                available_hires = [
                    h for h in HIREABLE_SPECIALISTS
                    if h["id"] not in existing_ids and h["id"] not in already_proposed
                ]
                if available_hires:
                    hire = available_hires[0]
                    director = next((a for a in STATE["agents"] if a["id"] == "strategist"), STATE["agents"][0])
                    director["status"] = "requesting"
                    director["pendingHire"] = hire
                    director["pendingRequest"] = f"🤝 درخواست استخدام و تفویض کار: {hire['proposalText']}"
                    director["lastUpdated"] = now_str()
                    add_log_locked(f"{director['name']} پیشنهاد استخدام «{hire['name']}» را ثبت کرد.", "ask")
                    save_state(STATE)
                self._send_json(STATE)
                return

            if parsed.path == "/api/resolve":
                agent_id = data.get("agentId")
                allow = bool(data.get("allow", True))
                allow_all = bool(data.get("allowAll", False))

                targets = (
                    [a for a in STATE["agents"] if a["status"] == "requesting"]
                    if allow_all
                    else [a for a in STATE["agents"] if a["id"] == agent_id and a["status"] == "requesting"]
                )

                for agent in targets:
                    pending_hire = agent.get("pendingHire")
                    if allow:
                        agent["approvedCount"] = agent.get("approvedCount", 0) + 1
                        grant_xp_locked(agent, 25)
                        if agent.get("lastAskedKey"):
                            gp = agent.setdefault("grantedPermissions", [])
                            if agent["lastAskedKey"] not in gp:
                                gp.append(agent["lastAskedKey"])
                        if pending_hire:
                            new_agent = {
                                **pending_hire,
                                "status": "working",
                                "pendingRequest": None,
                                "pendingHire": None,
                                "approvedCount": 0,
                                "completedCycles": 1,
                                "level": 1,
                                "xp": 30,
                                "xpToNext": 100,
                                "rank": get_rank(1),
                                "learnedLessons": [f"استخدام‌شده توسط {pending_hire.get('hiredBy', agent['name'])}"],
                                "currentTask": pending_hire["autonomous_tasks"][0],
                                "sampleOutput": pending_hire["outputs"][0],
                                "lastUpdated": now_str()
                            }
                            STATE["agents"].append(new_agent)
                            add_log_locked(f"🎉 نیروی جدید «{new_agent['name']}» استخدام شد و پشت میزش نشست!", "allow")
                        else:
                            agent["sampleOutput"] = random.choice(agent["outputs"])
                            add_log_locked(f"تصمیم مهم {agent['name']} توسط مدیر اصلی Allow شد (+25 XP).", "allow")
                    else:
                        add_log_locked(f"درخواست {agent['name']} رد شد.", "deny")
                    agent["status"] = "working"
                    agent["pendingRequest"] = None
                    agent["pendingHire"] = None
                    agent["lastUpdated"] = now_str()

                save_state(STATE)
                self._send_json(STATE)
                return

            if parsed.path == "/api/mentor-upgrade":
                STATE["mentorVisitsCount"] = STATE.get("mentorVisitsCount", 0) + 1
                STATE["lastMentorVisit"] = datetime.now().strftime("%Y/%m/%d - %H:%M")
                for agent in STATE["agents"]:
                    pool = MENTOR_UPGRADES.get(agent["id"], [])
                    if pool:
                        new_lesson = random.choice(pool)
                        grant_xp_locked(agent, 40, reason=new_lesson)
                        agent["sampleOutput"] = f"آپدیت جدید: {new_lesson}"
                        agent["lastUpdated"] = now_str()
                add_log_locked(f"🎓 بازدید مربی #{STATE['mentorVisitsCount']}: کل تیم آپدیت علمی شدند.", "allow")
                save_state(STATE)
                self._send_json(STATE)
                return

            if parsed.path == "/api/task":
                agent_id = data.get("agentId")
                task_text = (data.get("task") or "").strip()
                for agent in STATE["agents"]:
                    if agent["id"] == agent_id and task_text:
                        agent["currentTask"] = f"دستور مدیر اصلی: «{task_text}»"
                        agent["lastUpdated"] = now_str()
                        add_log_locked(f"دستور مهم به {agent['name']} ابلاغ شد: «{task_text}»", "info")
                        save_state(STATE)
                        break
                self._send_json(STATE)
                return

            if parsed.path == "/api/goals":
                for key in ("month1", "month2", "daily", "longTerm"):
                    if key in data and isinstance(data[key], str) and data[key].strip():
                        STATE["goals"][key] = data[key].strip()
                add_log_locked("📌 اهداف جدید روی تابلوی دیوار اتاق نصب شد.", "info")
                save_state(STATE)
                self._send_json(STATE)
                return

            if parsed.path == "/api/select-idea":
                idea_id = data.get("ideaId")
                pipe = STATE.setdefault("reelPipeline", {})
                chosen = next((i for i in pipe.get("ideaOptions", []) if i["id"] == idea_id), None)
                if chosen:
                    pipe["selectedIdea"] = chosen
                    pipe["stage"] = "handoff_complete"
                    STATE.setdefault("goals", {})["daily"] = f"هدف ریلز فردا: {chosen['title']}"
                    for a in STATE["agents"]:
                        if a.get("isDeputy") or a["id"] == "deputy":
                            a["status"] = "working"
                            a["pendingRequest"] = None
                            a["sampleOutput"] = f"موضوع «{chosen['title']}» توسط شما انتخاب شد و به کل تیم ابلاغ گردید."
                    pipe["handoffHistory"] = [
                        f"۱. ✅ شما ایده «{chosen['title']}» را به آرش تایید دادید.",
                        f"۲. ✍️ پرامپت‌نویس: پرامپت NotebookLM با قلاب «{chosen['hook']}» ساخته شد.",
                        "۳. 👁️ ناظر (Vision QC): ابعاد ۱۰۸۰×۱۹۲۰، حاشیه امن زیرنویس و لحن روانشناسی تایید شد.",
                        "۴. 🔎 سئو: کلمات کلیدی و هشتگ‌های تاریخ ایران اضافه شد.",
                        f"۵. 📊 کوانت (آمار و احتمال): ساعت طلایی {chosen['bestHour']} با {chosen['viralScore']} ثبت گردید."
                    ]
                    outs = [o for o in STATE.setdefault("reelOutputs", []) if o.get("title") != chosen["title"]]
                    outs.insert(0, {
                        "id": f"out_{chosen['id']}_{int(time.time())}",
                        "title": chosen["title"],
                        "slot": chosen["bestHour"],
                        "status": "پرامپت و سناریو آماده ساخت در NotebookLM ✓",
                        "fileName": "",
                        "specs": "1080×1920 (9:16) · ۶۰ ثانیه · تایید ناظر و سئو",
                        "summary": f"قلاب ۳ ثانیه‌ای: {chosen['hook']}",
                        "caption": f"{chosen['hook']}\n\nنظر شما درباره این شاهکار تاریخ ایران چیه؟ 👇\n\n#تاریخ_ایران #ایران_باستان #عجایب_تاریخ #نوتبوک_ال_ام"
                    })
                    add_log_locked(
                        f"🚀 آرش انتخاب شما («{chosen['title']}») را گرفت و زنجیره پرامپت، ناظر، سئو و کوانت اجرا شد!",
                        "allow"
                    )
                    save_state(STATE)
                self._send_json(STATE)
                return

            if parsed.path == "/api/approve-launch":
                bp = STATE.setdefault("launchBlueprint", {})
                bp["pageSetupApproved"] = True
                add_log_locked("🚀 فعالیت تیم روی پیج فعلی شما (تاریخ شگفت‌انگیز ایران) قفل و تایید شد!", "allow")
                save_state(STATE)
                self._send_json(STATE)
                return

            if parsed.path == "/api/chat-agent":
                agent_id = data.get("agentId")
                msg_text = (data.get("message") or "").strip()
                agent = next((a for a in STATE["agents"] if a["id"] == agent_id), None)
                if agent and msg_text:
                    hist = agent.setdefault("chatHistory", [])
                    hist.append({"sender": "user", "time": now_str(), "text": msg_text})

                    if agent.get("isLiveReporter") or agent["id"] == "live_reporter":
                        goal_txt = STATE.get("goals", {}).get("daily", "تولید ریلز تاریخ ایران")
                        waiting = [a["name"].split(" ")[0] for a in STATE["agents"] if a["status"] == "requesting"]
                        waiting_str = f"منتظر تایید شما: {', '.join(waiting)}" if waiting else "هیچ مورد منتظر تاییدی نیست"
                        deputy_cnt = STATE.get("deputyAutoCount", 0)
                        outs_cnt = len(STATE.get("reelOutputs", []))
                        reply = (
                            f"📡 خلاصه وضعیت لحظه‌ای تیم روی هدف «{goal_txt}»:\n"
                            f"۱) رصد و پرامپت‌نویسی: رادار، پالس، اسپارک و پرامپت‌نویس در حال آماده‌سازی ایده و پرامپت NotebookLM هستند.\n"
                            f"۲) کنترل کیفیت و سئو: ناظر (ابعاد ۹:۱۶ و روانشناسی)، کوانت (ساعت طلایی) و اکو (کپشن) فعال‌اند.\n"
                            f"۳) مدیریت و صف خروجی: آرش تا الان {deputy_cnt} کار عادی را خودکار تایید کرده؛ ویدیوی آماده در صف: {outs_cnt} مورد؛ {waiting_str}."
                        )
                        agent["currentTask"] = "ارائه گزارش زنده و صوتی از مرحله فعلی کل تیم"
                        agent["sampleOutput"] = reply
                        add_log_locked("📡 راوی گزارش خلاصه مرحله فعلی کل تیم را ارائه داد.", "info")
                    elif agent.get("isInstantExecutor") or agent["id"] == "hesam":
                        # Hesam executes immediately and delivers output straight to management room WITHOUT touching Wall Goal Board!
                        instant_reply = generate_agent_reply(agent, msg_text)
                        reply = (
                            f"⚡ انجام شد (بدون ثبت در تابلوی اهداف):\n"
                            f"{instant_reply}"
                        )
                        agent["currentTask"] = f"اجرای فوری کامل شد: «{msg_text}»"
                        agent["sampleOutput"] = reply
                        add_log_locked(f"⚡ حسام دستور فوری «{msg_text}» را همان لحظه انجام داد و خروجی را تحویل داد.", "allow")
                    elif agent.get("isCommander") or agent["id"] == "mohammad":
                        # Mohammad updates the Wall Goal & assigns specialized tasks to the entire team!
                        STATE.setdefault("goals", {})["daily"] = f"هدف ریلز فردا: {msg_text}"
                        role_orders = {
                            "competitor": f"بررسی رقبای وایرال در موضوع «{msg_text}»",
                            "ideas": f"طراحی ۳ هوک ۳ ثانیه‌ای و سناریو برای «{msg_text}»",
                            "prompt_pro": f"نگارش پرامپت NotebookLM درباره «{msg_text}»",
                            "qc_anim": f"کنترل ابعاد ۹:۱۶، انیمیشن و لحن روانی «{msg_text}»",
                            "trends": f"استخراج مقالات معتبر و ساعت طلایی برای «{msg_text}»",
                            "comments": f"نگارش کپشن تعاملی و سوال پایانی درباره «{msg_text}»",
                            "quant": f"محاسبه احتمال وایرال شدن و زمان اوج ویو برای «{msg_text}»",
                            "strategist": f"طراحی کاور و هماهنگی خروجی نهایی «{msg_text}»"
                        }
                        assigned_names = []
                        for a in STATE["agents"]:
                            if a["id"] not in ("mohammad", "deputy"):
                                a["currentTask"] = role_orders.get(a["id"], f"کار تخصصی روی ریلز فردا: «{msg_text}»")
                                a["lastUpdated"] = now_str()
                                assigned_names.append(a["name"].split(" ")[0])

                        reply = (
                            f"چشم! دستور شما درباره «{msg_text}» روی تابلوی هدف فردا ثبت شد و الان به همه تیم "
                            f"({', '.join(assigned_names)}) ابلاغ کردم تا ریلز فردا دقیقاً روی همین هدف ساخته شود."
                        )
                        add_message_locked(
                            "🎙️ محمد ← کل تیم",
                            f"دستور جدید مالک برای ریلز فردا: «{msg_text}». همه اعضا روی این هدف متمرکز شوند!",
                            to_team=True
                        )
                        add_log_locked(f"🎙️ محمد دستور ریلز فردا («{msg_text}») را به کل تیم ابلاغ کرد.", "allow")
                    else:
                        reply = generate_agent_reply(agent, msg_text)
                        agent["currentTask"] = f"در حال انجام درخواست مستقیم شما: «{msg_text}»"
                        add_log_locked(f"💬 گفتگوی مستقیم با {agent['name']} ({agent.get('aiModel', 'Gemini')})", "info")

                    hist.append({"sender": "agent", "time": now_str(), "text": reply})
                    agent["chatHistory"] = hist[-20:]
                    agent["lastUpdated"] = now_str()
                    add_message_locked(
                        f"{agent['prop']} {agent['name']} ← 🏆 شما (گفتگوی مستقیم)",
                        reply,
                        to_team=False
                    )
                    save_state(STATE)
                self._send_json(STATE)
                return

            if parsed.path == "/api/set-model":
                agent_id = data.get("agentId")
                model_name = (data.get("aiModel") or "").strip()
                agent = next((a for a in STATE["agents"] if a["id"] == agent_id), None)
                if agent and model_name:
                    agent["aiModel"] = model_name
                    add_log_locked(f"🧠 مدل هوش مصنوعی {agent['name']} به {model_name} تغییر یافت.", "info")
                    save_state(STATE)
                self._send_json(STATE)
                return

            if parsed.path == "/api/send-message":
                msg_text = (data.get("message") or "").strip()
                if msg_text:
                    add_message_locked("🏆 شما (مالک) ← 👑 آرش و کل تیم", msg_text, to_team=False)
                    # CEO acknowledges & distributes to relevant agents
                    add_message_locked(
                        "👑 آرش (مدیرعامل) ← 🏆 شما (مالک)",
                        f"چشم رئیس! پیام شما («{msg_text}») به تیم ابلاغ شد و در حال اجراست.",
                        to_team=False
                    )
                    for a in STATE["agents"]:
                        if not a.get("isDeputy"):
                            a["currentTask"] = f"در حال اجرا طبق پیام جدید مالک: «{msg_text}»"
                            a["lastUpdated"] = now_str()
                    add_log_locked(f"💬 پیام مالک به کل تیم ابلاغ شد: «{msg_text}»", "info")
                    save_state(STATE)
                self._send_json(STATE)
                return

            if parsed.path == "/api/toggle":
                STATE["autoSimulate"] = not STATE.get("autoSimulate", True)
                status_txt = "روشن" if STATE["autoSimulate"] else "متوقف"
                add_log_locked(f"حالت کاری ۲۴ ساعته {status_txt} شد.", "info")
                save_state(STATE)
                self._send_json(STATE)
                return

        self.send_error(404, "Unknown API endpoint")


def main():
    worker = threading.Thread(target=autonomous_worker_loop, daemon=True)
    worker.start()
    server = ThreadingHTTPServer(("0.0.0.0", PORT), StudioHandler)
    print(f"24/7 Iranian History Creator Room running at http://localhost:{PORT}")
    server.serve_forever()


if __name__ == "__main__":
    main()
