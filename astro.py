# -*- coding: utf-8 -*-
"""قسم «عالم الفلك والأبراج»: توليد كل صفحات القسم من astro.json."""
import json, os, hashlib
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import build as B

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "astro.json"), encoding="utf-8") as _f:
    DATA = json.load(_f)
SIGNS = DATA["signs"]
ELEMENTS = DATA["elements"]
AST = DATA["astronomy"]
BY_SLUG = {s["slug"]: s for s in SIGNS}
NAME2SLUG = {s["name"]: s["slug"] for s in SIGNS}
EL_BY = {e["slug"]: e for e in ELEMENTS}
TZ = ZoneInfo("Africa/Cairo")
esc = B.esc
SITE = B.SITE_URL
AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو",
             "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
AR_DAYS = ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]


def today():
    return datetime.now(TZ).date()


def ar_day(d):
    return f"{AR_DAYS[d.weekday()]} {d.day} {AR_MONTHS[d.month - 1]} {d.year}"


def ar_iso(iso):
    y, m, dd = [int(x) for x in iso.split("-")]
    return f"{dd} {AR_MONTHS[m - 1]} {y}"


def pick(seed, seq):
    return seq[int(hashlib.sha256(seed.encode("utf-8")).hexdigest(), 16) % len(seq)]


def score(seed, lo=2, hi=5):
    return lo + int(hashlib.sha256(seed.encode("utf-8")).hexdigest(), 16) % (hi - lo + 1)


GEN = [
 "يومك يبدأ بخطوة عملية صغيرة تفتح بابًا أكبر مما تتوقع.",
 "فرصة تظهر في وقت لا تحسبه، والانتباه للتفاصيل يصنع الفرق.",
 "طاقة يومك مرتفعة، لكن الصبر على من هو أبطأ منك هو الاختبار.",
 "قرار أرجأته وقتًا طويلًا يقترب من لحظة الحسم.",
 "كلمة من شخص قريب تغيّر نظرتك لموضوع شغل بالك.",
 "التنظيم اليوم يوفر عليك أسبوعًا من الفوضى لاحقًا.",
 "شيء صغير يُصلح اليوم أفضل من خطة كبيرة تؤجَّل.",
 "خبر يصل في الصباح يعيد ترتيب أولوياتك.",
]
LOVE = [
 "حديث صريح مع الشريك يزيل سوء فهم قديمًا.",
 "الاهتمام بالتفاصيل الصغيرة يترك أثرًا أكبر من كلام كثير.",
 "قد تحتاج مساحة، وقول ذلك بوضوح أفضل من الانسحاب.",
 "لقاء عابر قد يفتح بابًا لعلاقة جديدة إن أعطيتها وقتًا.",
 "الغيرة اليوم لا مكان لها؛ اسأل قبل أن تستنتج.",
 "وقت مشترك بلا هواتف يعيد الدفء لعلاقتك.",
]
WORK = [
 "مهمة تُنجز اليوم تفتح لك بابًا في الأسبوع القادم.",
 "زميل يحتاج مساعدتك، والمساندة اليوم تعود عليك لاحقًا.",
 "نقد يصل إليك اليوم مفيد إن فصلته عن مشاعرك.",
 "فرصة تدريب أو تعلّم تظهر، ولا تؤجلها.",
 "تنظيم ملفاتك ومهامك اليوم يوفّر عليك ارتباكًا قريبًا.",
 "الوقت المناسب لطلب ما تستحقه هو اليوم.",
]
MONEY = [
 "مصروف صغير متكرر هو ما يستنزف ميزانيتك؛ راجعه اليوم.",
 "دخل إضافي يظهر من مهارة عندك لم تستثمرها بعد.",
 "أجّل قرارًا ماليًا كبيرًا يومًا واحدًا حتى تتضح الصورة.",
 "فاتورة أو التزام قديم يحتاج مراجعة، لا تنسه.",
 "لا تُقرض مبلغًا تحت ضغط الموقف؛ وضّح حدودك.",
 "قارن قبل أن تشتري؛ الفرق يستحق دقائق من وقتك.",
]
WEEK = [
 "أسبوع يميل إلى الحركة: مهام متراكمة تُنجز إن رتّبتها من أول يوم.",
 "أسبوع هادئ نسبيًا، مناسب لترتيب ما أُجّل ومراجعة الأهداف.",
 "تواصل مهم يصل في منتصف الأسبوع ويغيّر خطة كنت واضعها.",
 "طاقتك أعلى في أول الأسبوع، فاستغلها في المهام الصعبة.",
 "أسبوع يحتاج صبرًا في التعامل مع من يخالفك الرأي.",
 "أسبوع جيد للعلاقات: مكالمة تأخرت طويلًا تُصلح شيئًا.",
]
MONTH = [
 "شهر يفتح ملفًا قديمًا من جديد، ويحتاج قرارًا واضحًا لا تأجيلًا.",
 "شهر مناسب للبناء الهادئ: خطوات صغيرة تتراكم إلى نتيجة ملموسة.",
 "الشهر يحمل فرصة مالية تحتاج قراءة دقيقة قبل الإقدام.",
 "شهر علاقاتي بطبيعته: لقاءات واتصالات تفتح أبوابًا.",
 "شهر يحتاج انتباهًا للصحة والراحة، لا للعمل وحده.",
 "تغيير في نمط العمل أو المكان يظهر في النصف الثاني من الشهر.",
]


GEN_B = ["ابدأ بالأصعب قبل أن تتفرع بك المهام.", "لا تشرح قرارك أكثر من مرة؛ من فهم فهم.",
 "خطوة صغيرة اليوم أفضل من خطة مؤجلة.", "اسأل سؤالًا واحدًا صريحًا بدل التخمين.",
 "خصّص وقتًا لنفسك في وسط اليوم.", "أجّل ردًا غاضبًا ساعة واحدة فقط.",
 "رتّب أولوياتك على ورقة قبل أن تبدأ.", "أنجز مهمة واحدة حتى النهاية قبل غيرها."]
LOVE_B = ["اسمع أكثر مما تتكلم الليلة.", "اعتذار بسيط يفتح بابًا أُغلق بالصمت.",
 "لا تقارن علاقتك بعلاقات الآخرين.", "وقت قصير لكنه حاضر أفضل من ساعات مشغولة.",
 "وضّح ما تريده بدل أن تنتظر أن يُفهم.", "احترم مساحة الطرف الآخر وستعود العلاقة أقرب."]
WORK_B = ["اطلب توضيحًا مكتوبًا لكل اتفاق شفهي.", "لا تحمل مسؤولية ليست لك.",
 "أنهِ ما بدأته قبل أن تبدأ جديدًا.", "اكتب ما أنجزته اليوم؛ سيُفيدك قريبًا.",
 "تعلّم أداة واحدة توفّر عليك وقتًا كل أسبوع.", "قارن بين خيارين لا بين عشرة."]
MONEY_B = ["اكتب مصروف اليوم؛ الوعي وحده يوفّر.", "لا تشترِ تحت ضغط الوقت.",
 "راجع اشتراكًا لا تستخدمه.", "خصّص مبلغًا صغيرًا للطوارئ كل أسبوع.",
 "اسأل عن السعر النهائي قبل أن توافق.", "أجّل قرارًا ماليًا كبيرًا يومًا واحدًا."]
GEN_C = ["النتيجة تظهر بعد أيام لا اليوم، فلا تحكم مبكرًا.",
 "ما يبدو تعطيلًا اليوم قد يكون حماية.", "الهدوء في الرد يمنحك أفضلية.",
 "التركيز على شيء واحد يصنع الفرق.", "من يسأل بوضوح يحصل على إجابة واضحة.",
 "الصبر اليوم أرخص من الإصلاح غدًا.", "لا تتنازل عن وقت راحتك.", "الاعتراف بالخطأ يوفّر عليك أسبوعًا."]
LOVE_C = ["الحديث المباشر يوفّر أسبوعًا من التخمين.", "التقدير المعلن يغيّر المزاج.",
 "الثقة تُبنى بالتفاصيل الصغيرة.", "لا تُصدر حكمًا قبل أن تسمع.",
 "المساحة المحترمة تقرّب أكثر من الملاحقة.", "الوضوح أرحم من الترقب."]
WORK_C = ["الوقت الذي تحميه اليوم هو إنتاجك غدًا.", "لا تتنازل عن جودة ما تضع اسمك عليه.",
 "الزميل الهادئ قد يحمل معلومة تحتاجها.", "خطة مكتوبة تنجو من يوم مزدحم.",
 "اطلب مراجعة قبل التسليم لا بعده.", "التركيز على مهمة واحدة يضاعف الإنجاز."]
MONEY_C = ["الميزانية المكتوبة تكشف ما لا تراه العين.", "الفرق بين الرغبة والحاجة واضح إن كتبته.",
 "دخل إضافي صغير منتظم أفضل من دفعة عابرة.", "لا توقّع التزامًا وأنت غاضب.",
 "الاستشارة قبل الشراء توفّر أكثر من الخصم.", "وفّر أولًا ثم اشترِ، لا العكس."]


def compose(seed, a, b, c):
    return f'{pick(seed + "1", a)} {pick(seed + "2", b)} {pick(seed + "3", c)}'


# -*- coding: utf-8 -*-
SIGN_OPEN = {
 "alhamal": {
  "g": ["تبدأ اليوم قبل أن يكتمل التصور، وهذا نفسه ما يفتح الطريق.",
        "دفعتك الأولى هذا الصباح تسبق تردد من حولك، فاستثمرها في مهمة واحدة."],
  "l": ["اندفاعك في الكلام قد يسبق ما تشعر به فعلًا؛ امهله ساعة قبل أن تشرح.",
        "مبادرة منك تفتح حديثًا مؤجلًا، لكن ابدأ بسؤال لا بحكم."],
  "w": ["قرار سريع اليوم في مصلحتك بشرط أن يكون صغيرًا وقابلًا للتصحيح.",
        "لا تفتح معركة جديدة قبل أن تغلق التي تركتها معلّقة."],
  "m": ["مصروف مباغت اليوم سببه الحماس لا الحاجة؛ راجعه قبل الدفع.",
        "فرصة ربح سريعة تحتاج قراءة ثانية قبل أن تضع فيها مالك."],
 },
 "althawr": {
  "g": ["إيقاعك الهادئ اليوم يتفوق على أي استعجال حولك.",
        "تثبيت ما بنيته أهم اليوم من البدء في شيء جديد."],
  "l": ["قربك الهادئ يُقرأ أفضل من كلام كثير؛ لا تشرح مشاعرك، أظهرها بفعل صغير.",
        "تشبثك بموقفك قد يطيل خلافًا ينتهي بجملة واحدة لو قلتها أولًا."],
  "w": ["مهمة روتينية تنجزها بدقة اليوم تفتح ثقة لا تُشترى.",
        "لا تقبل تعديلًا على خطة متفق عليها قبل أن ترى سببه مكتوبًا."],
  "m": ["ميزانيتك تحتمل اليوم قرارًا واحدًا فقط، فاختره بعناية.",
        "قيمة ما تملكه أكبر من سعر ما يعرض عليك اليوم؛ لا تستبدل بسرعة."],
 },
 "aljawza": {
  "g": ["كلامك اليوم يفتح أبوابًا، لكن اختيار من تتحدث معه هو الأهم.",
        "معلومتان تصلانك اليوم تغيّران ترتيب أولوياتك، فاسمع قبل أن ترد."],
  "l": ["حديث مطوّل اليوم قد يحل ما لم يحله الصمت؛ لكن اختر الوقت المناسب.",
        "اهتمامك الموزع على أكثر من جهة يُقرأ إهمالًا عند من ينتظرك."],
  "w": ["فكرتك تُقبل اليوم إن قدمتها مكتوبة لا شفاهة.",
        "أكثر من مهمة تفتحها اليوم ستترك نصفها معلقًا؛ أغلق واحدة أولًا."],
  "m": ["مصاريف صغيرة متفرقة اليوم هي التي تختبر ميزانيتك لا المصروف الكبير.",
        "عرض مالي يصل عبر رسالة يحتاج تحققًا قبل أي رد."],
 },
 "alsaratan": {
  "g": ["حدسك اليوم أدق من تحليلك، لكن لا تبنِ عليه قرارًا نهائيًا وحده.",
        "بيتك ومكانك الهادئ هما مصدر طاقتك اليوم، فابدأ منهما."],
  "l": ["حاجتك إلى الطمأنينة اليوم واضحة؛ قلها بصراحة بدل أن تنتظر من يلاحظ.",
        "ذكرى قديمة تعود اليوم، ولا داعي لفتح ملف أُغلق بالاتفاق."],
  "w": ["تعمل أفضل اليوم خلف الكواليس لا في الواجهة، فلا تعتذر عن ذلك.",
        "زميل يقرأ نبرتك أكثر من كلماتك؛ اضبط الإيميل قبل الإرسال."],
  "m": ["قرار مالي مرتبط بالأسرة اليوم يحتاج مشورة لا استقلالًا.",
        "ادخار صغير تبدأه اليوم أهم من مبلغ كبير تؤجله."],
 },
 "alasad": {
  "g": ["حضورك اليوم يسبق كلامك، فاجعله في خدمة فكرة لا في خدمة إعجاب.",
        "منصبك أو دورك يضعك في الواجهة اليوم، والنتيجة تُقاس بما أنجزت لا بما قلت."],
  "l": ["تقدير صريح تنتظره من قريب منك لن يأتي وحده؛ ابدأ أنت بجملة صادقة.",
        "كبرياؤك اليوم قد يمنعك من اعتذار بسيط يوفّر أسبوعًا من الجفاء."],
  "w": ["قيادة اجتماع اليوم أفضل من إدارة تفاصيله؛ فوّض ما لا يخصك.",
        "اسمك على العمل يعني أن الجودة مسؤوليتك، لا المجاملة."],
  "m": ["إنفاق اليوم على المظهر لا على الحاجة؛ فرّق بينهما قبل الشراء.",
        "دخلك يرتفع اليوم بقيمة عملك لا بطلبك، فاعرض ما أنجزته بالأرقام."],
 },
 "aladhraa": {
  "g": ["دقتك اليوم تكشف خطأً صغيرًا كان سيكبر؛ صححه بهدوء دون محاضرة.",
        "ترتيبك للأولويات اليوم أهم من سرعتك، فابدأ بما يترتب عليه غدك."],
  "l": ["نقدك اللطيف اليوم قد يُفهم أقسى مما تقصد؛ خفّف الصياغة.",
        "اهتمامك بالتفاصيل يجعل من حولك يشعرون بأنهم مرئيون؛ لا تنسَ نفسك."],
  "w": ["مراجعة عمل قديم اليوم توفّر عليك إعادة كتابته غدًا.",
        "لا تحمل أخطاء غيرك على عاتقك؛ صحح ما يخصك ووضّح الحد."],
  "m": ["جدول مصاريف بسيط اليوم يوفّر عليك مفاجأة نهاية الشهر.",
        "مبلغ صغير في مكانه الصحيح أفضل من مبلغ كبير بلا خطة."],
 },
 "almizan": {
  "g": ["توازنك اليوم مطلوب من طرفين، فاحذر أن تحمل حاجة غيرك على حسابك.",
        "قرار عادل تتخذه اليوم يحتاج أن تسمع الطرفين لا أن ترضيهما."],
  "l": ["جمال التفاصيل اليوم يقرّبك، لكن الحسم في كلمة واحدة أهم.",
        "ترددك في قول ما تريد يُطيل انتظار من ينتظر إشارة منك."],
  "w": ["شراكة أو اتفاق اليوم يحتاج بنودًا واضحة لا نوايا حسنة.",
        "وساطتك بين زميلين تنفع إن بقيت خارج النزاع نفسه."],
  "m": ["مقارنة إنفاقك بغيرك اليوم تُفسد قرارك؛ قِس على هدفك.",
        "تقسيم مبلغ بين التزامين اليوم يحتاج ترتيبًا لا توفيقًا."],
 },
 "alaqrab": {
  "g": ["حدسك اليوم يلتقط ما لا يُقال، لكن التصرف بناءً عليه يحتاج تحققًا.",
        "قوة تركيزك اليوم تأتي من قلة الكلام لا من كثرته."],
  "l": ["عمق مشاعرك اليوم قد يخيف من لا يعرفك؛ اكشف بقدر ما يُحتمل.",
        "شك قديم يعود اليوم بلا دليل جديد؛ لا تبنِ عليه قرارًا."],
  "w": ["معلومة تصل إليك اليوم تُستعمل في وقتها لا في لحظة الغضب.",
        "تحفظك على خطة العمل في محله؛ اطلب مراجعتها بلا اتهام."],
  "m": ["قرار مالي كبير اليوم يحتاج ليلة تفكير قبل التوقيع.",
        "مال مشترك اليوم يحتاج توثيقًا لا ثقة شفاهة."],
 },
 "alqaws": {
  "g": ["خطتك اليوم تحتاج خطوة أولى ملموسة، لا صورة كبيرة عن النهاية.",
        "تفاؤلك اليوم يفتح فرصة، والتفاصيل هي التي تحفظها."],
  "l": ["صراحتك اليوم محبوبة إن كانت لطيفة؛ لا تجعلها محاضرة.",
        "مساحة الحرية التي تطلبها اليوم مفهومة إن حددت متى تعود."],
  "w": ["تعلم مهارة جديدة اليوم يفيد أكثر من إتمام مهمة معتادة.",
        "وعدك اليوم يُقاس بما تسلمه في موعده لا بما تعد به."],
  "m": ["مصروف السفر أو الترفيه اليوم يحتاج سقفًا مكتوبًا.",
        "استثمار يبدو مغامرة اليوم يحتاج رأيًا ثانيًا قبل الإقدام."],
 },
 "aljady": {
  "g": ["ساعات عملك اليوم تساوي أسبوعًا إن رتبتها من الأصعب للأسهل.",
        "التزامك اليوم يُلاحظ من صاحب قرار، فلا تخفِ إنجازك.",
        "تفويض مهمة صغيرة اليوم يحرر وقتك للأهم."],
  "l": ["انشغالك اليوم قد يُقرأ إهمالًا؛ رسالة قصيرة تكفي.",
        "صلابتك اليوم في موضعها إن تركت مساحة لمن يختلف معك."],
  "w": ["مهمة إدارية مؤجلة اليوم هي التي تعطلك غدًا؛ أنهاها الآن.",
        "لا تعتذر عن طلب وقت إضافي إن كان الطلب مبررًا بالأرقام."],
  "m": ["خطة ادخار طويلة اليوم أهم من مكسب سريع.",
        "مراجعة التزام شهري اليوم تكشف بندًا يمكن تقليله."],
 },
 "aldalw": {
  "g": ["فكرتك المختلفة اليوم تحتاج شرحًا بسيطًا حتى تُفهم، لا تصحيحًا.",
        "انتباهك للناس اليوم أفضل من انتباهك للشاشة؛ فيه خبر يخصك."],
  "l": ["مساحتك الشخصية اليوم ضرورية، وشرحها بهدوء يمنع سوء الفهم.",
        "اهتمامك بمن يختلف عنك اليوم يفتح صداقة غير متوقعة."],
  "w": ["حل غير تقليدي اليوم يعمل إن جربته على نطاق صغير أولًا.",
        "اجتماع اليوم يحتاج منك سؤالًا لا عرضًا؛ اسأل أولًا."],
  "m": ["اشتراك رقمي تنساه اليوم يخصم بلا فائدة؛ راجعه.",
        "قرار مالي بالشراكة يحتاج حدودًا واضحة قبل البدء."],
 },
 "alhut": {
  "g": ["طاقتك اليوم أفضل في العمل الهادئ، فلا تقارن إيقاعك بإيقاع غيرك.",
        "حساسيتك اليوم تكشف مزاج من حولك قبل كلامهم؛ استخدمها في التخفيف لا في التأويل."],
  "l": ["مشاعرك اليوم أقرب إلى السطح، وقولها بصدق أرحم من إخفائها.",
        "انسحابك اليوم قد يُفهم هروبًا؛ أخبر من يهمه أمرك أنك تحتاج وقتًا."],
  "w": ["عمل إبداعي اليوم يحتاج وقتًا بلا مقاطعة؛ احجزه لنفسك.",
        "طلب مساعدة اليوم ليس ضعفًا، بل توفير لوقت كنت ستضيعه."],
  "m": ["قرار مالي اليوم يتأثر بمزاجك؛ أجله ساعة على الأقل.",
        "مبلغ صغير تتصدق به اليوم لا يضر ميزانيتك إن كان مخططًا."],
 },
}


ELEMENT_NOUN = {"fire": "النار", "earth": "التراب", "air": "الهواء", "water": "الماء"}


def outlook(sign, d):
    s = sign["slug"]
    base = f"{s}-{d.isoformat()}"
    iso = d.isocalendar()
    op = SIGN_OPEN.get(s, {})

    def line(kind, pool_b, pool_c, fallback):
        # الجملة الافتتاحية خاصة بالبرج نفسه، فلا تتكرر بين برجين في اليوم نفسه
        first = pick(base + "-open-" + kind, op[kind]) if op.get(kind) else pick(base + "-1", fallback)
        return f'{first} {pick(base + "-" + kind + "2", pool_b)} {pick(base + "-" + kind + "3", pool_c)}'

    return {
        "date": ar_day(d),
        "gen": line("g", GEN_B, GEN_C, GEN),
        "love": line("l", LOVE_B, LOVE_C, LOVE),
        "work": line("w", WORK_B, WORK_C, WORK),
        "money": line("m", MONEY_B, MONEY_C, MONEY),
        "energy": score(base + "-e"),
        "week": pick(f"{s}-{iso[0]}-{iso[1]}", WEEK),
        "month": pick(f"{s}-{d.year}-{d.month}", MONTH),
    }


def moon_phase(d):
    ref = datetime(2000, 1, 6, 18, 14, tzinfo=timezone.utc)
    now = datetime(d.year, d.month, d.day, 21, 0, tzinfo=timezone.utc)
    age = ((now - ref).total_seconds() / 86400.0) % 29.530588853
    idx = int((age / 29.530588853) * 8 + 0.5) % 8
    return AST["moon_phases"][idx]["name"], round(age, 1)


def head_block(title, desc, path, ld=None, image=None, canonical=None):
    url = f"{SITE}/{path}"
    canon = f"{SITE}/{canonical}" if canonical else url
    img = image or f"{SITE}/favicon.png"
    extra = (
        f'<link rel="canonical" href="{esc(canon)}">'
        f'<meta property="og:type" content="website">'
        f'<meta property="og:site_name" content="هلا بالخليج">'
        f'<meta property="og:locale" content="ar_AR">'
        f'<meta property="og:url" content="{esc(url)}">'
        f'<meta property="og:title" content="{esc(title)}">'
        f'<meta property="og:description" content="{esc(desc)}">'
        f'<meta property="og:image" content="{esc(img)}">'
        f'<meta name="twitter:card" content="summary_large_image">'
        f'<meta name="twitter:title" content="{esc(title)}">'
        f'<meta name="twitter:description" content="{esc(desc)}">'
        f'<meta name="twitter:image" content="{esc(img)}">'
    )
    if ld:
        extra += ('<script type="application/ld+json">'
                  + json.dumps(ld, ensure_ascii=False, separators=(",", ":")) + "</script>")
    return extra


def page(title, desc, path, body, ld=None, breaking="", image=None, canonical=None):
    top = B.SHELL_TOP.format(
        title=title, desc=desc, breaking=breaking,
        extra_head=head_block(title, desc, path, ld, image, canonical), ga_tag=B.GA_TAG,
    )
    top += B.ad_slot("leaderboard")
    return top + '<div class="wrap">' + body + '</div>' + B.SHELL_FOOT


def crumbs(items):
    parts = [f'<a href="{h}">{esc(n)}</a>' if h else f"<span>{esc(n)}</span>" for n, h in items]
    return '<p class="crumbs">' + " ‹ ".join(parts) + "</p>"


def disclaimer():
    return ('<div class="astro-note"><b>تنبيه:</b> محتوى الأبراج والتوقعات هنا منشور على '
            'سبيل الترفيه وفق المعتقدات الفلكية الشائعة، وليس حقيقة علمية ولا نصيحة طبية '
            'أو مالية أو نفسية. الأحداث الفلكية الحقيقية مأخوذة من مصادر علمية مذكورة '
            'بأسمائها وتواريخها.</div>')


def sign_cards(active=None, d=None):
    d = d or today()
    out = []
    for s in SIGNS:
        o = outlook(s, d)
        el = EL_BY[s["element"]]
        out.append(f"""<a class="acard{" on" if s["slug"] == active else ""}" href="burj-{s["slug"]}.html">
<div class="ac-head"><span class="ac-name">{esc(s["name"])}</span><span class="ac-el">{esc(el["name"].replace("الأبراج ", ""))}</span></div>
<p class="ac-dates">{esc(s["dates"])}</p><p class="sc-today">{esc(o["gen"])}</p></a>""")
    return "".join(out)


def sign_body(s, d):
    o = outlook(s, d)
    el = EL_BY[s["element"]]
    ph, age = moon_phase(d)
    comp = lambda lst, cls: "".join(
        f'<a class="pill-link {cls}" href="burj-{NAME2SLUG[x]}.html">{esc(x)}</a>' for x in lst)
    strengths = "".join(f"<li>{esc(x)}</li>" for x in s["strengths"])
    weaknesses = "".join(f"<li>{esc(x)}</li>" for x in s["weaknesses"])
    others = "".join(f'<a class="mini" href="burj-{x["slug"]}.html">{esc(x["name"])}</a>'
                     for x in SIGNS if x["slug"] != s["slug"])
    return f"""{crumbs([("الرئيسية", "index.html"), ("عالم الفلك والأبراج", "astro.html"), (s["name"], None)])}
<h1 class="astro-h1">برج {esc(s["name"])} — الصفات والتوافق وتوقعات اليوم</h1>
<p class="astro-sub">{esc(s["dates"])} · العنصر: {esc(ELEMENT_NOUN.get(s["element"], el["name"]))} · يحكمه {esc(s["ruler"])} · رمزه {esc(s["symbol"])}</p>
<div class="hz" id="today">
<div class="hz-head"><h2>حظك اليوم — {esc(o["date"])}</h2><span class="hz-energy">الطاقة {o["energy"]}/5</span></div>
<p class="hz-main">{esc(o["gen"])}</p>
<div class="hz-grid">
<div><h3>الحب</h3><p>{esc(o["love"])}</p></div>
<div><h3>العمل</h3><p>{esc(o["work"])}</p></div>
<div><h3>المال</h3><p>{esc(o["money"])}</p></div>
</div>
<div class="hz-grid">
<div><h3>هذا الأسبوع</h3><p>{esc(o["week"])}</p></div>
<div><h3>هذا الشهر</h3><p>{esc(o["month"])}</p></div>
<div><h3>القمر اليوم</h3><p>{esc(ph)} — عمر القمر {age} يومًا.</p></div>
</div>
</div>
<p class="astro-line">ملخص اليوم لكل الأبراج الاثني عشر: <a href="{daily_name(d)}">حظك اليوم – {esc(ar_day(d))}</a></p>
<h2>صفات برج {esc(s["name"])}</h2>
<p>{esc(s["traits"])}</p>
<div class="two"><div><h3>أقوى ما فيه</h3><ul class="ticks">{strengths}</ul></div>
<div><h3>ما يحتاج ضبطه</h3><ul class="crosses">{weaknesses}</ul></div></div>
<h2>التوافق</h2>
<p><b>أفضل توافق:</b> {comp(s["best"], "good")}</p>
<p><b>توافق جيد:</b> {comp(s["good"], "good")}</p>
<p><b>يحتاج مجهودًا:</b> {comp(s["hard"], "hard")}</p>
<p><a class="more" href="compatibility.html">جدول التوافق الكامل بين الأبراج</a></p>
<h2>الحب والعمل والمال</h2>
<div class="three"><div><h3>الحب</h3><p>{esc(s["love"])}</p></div>
<div><h3>العمل</h3><p>{esc(s["work"])}</p></div>
<div><h3>المال</h3><p>{esc(s["money"])}</p></div></div>
<p class="astro-line">عنصره: <a href="element-{el["slug"]}.html">{esc(el["name"])}</a> · القمر اليوم: {esc(ph)} · يومه المفضل {esc(s["lucky_day"])} ورقمه {s["lucky_num"]}</p>
{disclaimer()}
<div class="sec-title"><h2>بقية الأبراج</h2></div>
<div class="minis">{others}</div>
<p class="more-links"><a href="astro.html">كل توقعات اليوم</a> · <a href="astronomy.html">الفلك الحقيقي</a> · <a href="meteors.html">زخات الشهب</a></p>"""


def element_body(e):
    signs = "".join(
        f'<a class="acard" href="burj-{x["slug"]}.html"><div class="ac-head">'
        f'<span class="ac-name">{esc(x["name"])}</span><span class="ac-el">{esc(x["dates"])}</span></div>'
        f'<p class="sc-today">{esc(x["traits"][:100])}…</p></a>'
        for x in (BY_SLUG[k] for k in e["signs"]))
    pairs = "".join(
        f'<div class="pair"><h3>{esc(EL_BY[k]["name"])}</h3><p>{esc(v)}</p></div>'
        for k, v in e["with"].items())
    return f"""{crumbs([("الرئيسية", "index.html"), ("عالم الفلك والأبراج", "astro.html"), (e["name"], None)])}
<h1 class="astro-h1">{esc(e["name"])}</h1>
<p class="astro-sub">{esc(e["short"])}</p>
<p class="astro-lead">{esc(e["desc"])}</p>
<div class="sec-title"><h2>أبراج {esc(e["name"].replace("الأبراج ", ""))}</h2></div>
<div class="agrid">{signs}</div>
<div class="sec-title"><h2>علاقتها بالعناصر الأخرى</h2></div>
<div class="pairs">{pairs}</div>
{disclaimer()}
<p class="more-links"><a href="astro.html">كل الأبراج والتوقعات</a> · <a href="compatibility.html">جدول التوافق</a></p>"""


def next_events(d):
    ev = [{"date": s["peak"], "name": s["name"], "kind": "زخة شهب"} for s in AST["showers"]]
    ev += [{"date": e["date"], "name": e["type"],
            "kind": "كسوف" if "شمس" in e["type"] else "خسوف"} for e in AST["eclipses2026"]]
    ev.sort(key=lambda x: x["date"])
    return [x for x in ev if x["date"] >= d.isoformat()]


def hub_body(d):
    sign_rows = "".join(
        f'<tr><td><a href="burj-{s["slug"]}.html">{esc(s["name"])}</a></td><td>{esc(s["dates"])}</td>'
        f'<td><a href="element-{s["element"]}.html">{esc(ELEMENT_NOUN.get(s["element"], EL_BY[s["element"]]["name"]))}</a></td>'
        f'<td>{esc(s["ruler"])}</td></tr>' for s in SIGNS)
    ph, _ = moon_phase(d)
    fut = next_events(d)
    nxt = fut[0]["name"] if fut else "لا حدث قريب"
    els = "".join(
        f'<a class="ecard" href="element-{e["slug"]}.html"><b>{esc(e["name"])}</b>'
        f'<span>{esc(e["short"])}</span></a>' for e in ELEMENTS)
    return f"""{crumbs([("الرئيسية", "index.html"), ("عالم الفلك والأبراج", None)])}
<h1 class="astro-h1">عالم الفلك والأبراج</h1>
<p class="astro-lead">توقعات الأبراج اليومية والأسبوعية والشهرية، وصفات الأبراج والتوافق بينها، والعناصر الأربعة. ومعها قسم منفصل للفلك الحقيقي: الكواكب والنجوم والمجرات والكسوف وزخات الشهب والأحداث الفلكية القادمة.</p>
<div class="hz" id="today">
<div class="hz-head"><h2>توقعات اليوم — {esc(ar_day(d))}</h2><span class="hz-energy">القمر: {esc(ph)}</span></div>
<p class="hz-main">توقعات الأبراج الاثني عشر لهذا اليوم منشورة مرة واحدة في صفحة واحدة: <a href="horoscope-{d.isoformat()}.html">حظك اليوم – {esc(ar_day(d))}</a>. توقعات اليوم تتغير مع كل يوم جديد، والنص الكامل لكل برج في صفحة برجه، وهذه الصفحة مدخل واحد إليها.</p>
</div>
<div class="sec-title"><h2>الأبراج الاثنا عشر</h2><span class="count">12 برجًا</span></div>
<div class="tablewrap"><table class="atable"><thead><tr><th>البرج</th><th>تواريخه</th><th>العنصر</th><th>يحكمه</th></tr></thead><tbody>{sign_rows}</tbody></table></div>
<div class="sec-title"><h2>العناصر الأربعة</h2></div>
<div class="egrid">{els}</div>
<div class="sec-title"><h2>من قسم الفلك</h2></div>
<div class="cgrid"><div class="cbox"><h3>الفلك الحقيقي</h3><ul>
<li><a href="astronomy.html">الكواكب والنجوم والمجرات</a><span class="ct">أساسيات علمية</span></li>
<li><a href="eclipses.html">الكسوف والخسوف</a><span class="ct">كسوف 2026</span></li>
<li><a href="meteors.html">زخات الشهب 2026</a><span class="ct">مواعيد الذروة</span></li>
<li><a href="calendar.html">الأحداث الفلكية القادمة</a><span class="ct">أقرب حدث: {esc(nxt)}</span></li>
<li><a href="moon.html">أطوار القمر</a><span class="ct">اليوم: {esc(ph)}</span></li>
</ul></div>
<div class="cbox"><h3>التنجيم</h3><ul>
<li><a href="compatibility.html">التوافق بين الأبراج</a><span class="ct">جدول كامل</span></li>
<li><a href="planets.html">الكواكب في التنجيم</a><span class="ct">دلالات الأجرام</span></li>
<li><a href="chinese.html">الأبراج الصينية</a><span class="ct">12 حيوانًا</span></li>
<li><a href="moon.html">القمر وأطواره في التنجيم</a><span class="ct">دلالة الطور</span></li>
</ul></div></div>
{disclaimer()}"""


ECLIPSES = [("2027-02-06", "كسوف حلقي للشمس", "7 دقائق 51 ثانية", "تشيلي والأرجنتين والمحيط الأطلسي"),
            ("2027-08-02", "كسوف كلي للشمس", "6 دقائق 23 ثانية", "المغرب وإسبانيا والجزائر وليبيا ومصر والسعودية واليمن والصومال"),
            ("2028-01-26", "كسوف حلقي للشمس", "10 دقائق 27 ثانية", "الإكوادور وبيرو والبرازيل وسورينام وإسبانيا والبرتغال"),
            ("2028-07-22", "كسوف كلي للشمس", "5 دقائق 10 ثوانٍ", "أستراليا ونيوزيلندا"),
            ("2029-01-14", "كسوف جزئي للشمس", "—", "أمريكا الشمالية والوسطى"),
            ("2029-06-12", "كسوف جزئي للشمس", "—", "القطب الشمالي وإسكندنافيا وألاسكا وشمال آسيا وكندا"),
            ("2029-07-11", "كسوف جزئي للشمس", "—", "جنوب تشيلي وجنوب الأرجنتين"),
            ("2029-12-05", "كسوف جزئي للشمس", "—", "جنوب الأرجنتين وجنوب تشيلي وأنتاركتيكا")]


def calendar_body(d):
    ecl_rows = "".join(f'<tr><td>{esc(ar_iso(x[0]))}</td><td>{esc(x[1])}</td><td>{esc(x[2])}</td>'
                       f'<td>{esc(x[3])}</td></tr>' for x in ECLIPSES)
    rows = "".join(
        f'<tr><td>{esc(ar_iso(x["date"]))}</td><td>{esc(x["name"])}</td><td>{esc(x["kind"])}</td></tr>'
        for x in next_events(d)[:12])
    return f"""{crumbs([("الرئيسية", "index.html"), ("عالم الفلك والأبراج", "astro.html"), ("الأحداث الفلكية", None)])}
<h1 class="astro-h1">الأحداث الفلكية القادمة</h1>
<p class="astro-lead">مواعيد الكسوف والخسوف وزخات الشهب في 2026 وما بعده، بالتواريخ المنشورة في المصادر العلمية المذكورة أسفل الصفحة.</p>
<div class="tablewrap"><table class="atable"><thead><tr><th>التاريخ</th><th>الحدث</th><th>النوع</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="astro-line">القائمة محدثة بتاريخ {esc(ar_day(d))}، وتُعاد مع كل بناء للموقع.</p>
<h2>الكسوف والخسوف 2027 – 2029</h2>
<div class="tablewrap"><table class="atable"><thead><tr><th>التاريخ</th><th>النوع</th><th>مدة الكسوف المركزي</th><th>أين يُرى الكسوف الكلي أو الحلقي</th></tr></thead><tbody>{ecl_rows}</tbody></table></div>
<p class="astro-line">من <a href="https://eclipse.gsfc.nasa.gov/SEdecade/SEdecade2021.html" target="_blank" rel="noopener nofollow">NASA — Solar Eclipses: 2021-2030</a>. أقرب كسوف كلي يمر بالخليج هو <b>2 أغسطس 2027</b>: مساره يعبر مصر والسعودية واليمن، ومدة الكسوف الكلي فيه 6 دقائق و23 ثانية.</p>
<h2>كيف تقرأ الجدول</h2>
<ul class="ticks">
<li>التواريخ هي التواريخ المنشورة في المصدر العلمي نفسه، لا تاريخ نشر أي خبر عنها.</li>
<li>ذروة زخة الشهب قد تظهر ليلة قبل الموعد المنشور أو بعده بحسب موقعك على الأرض، والفارق ساعات لا أيام.</li>
<li>الجدول يُبنى من جديد مع كل تحديث للموقع، فتظهر دائمًا أقرب الأحداث لا قائمة قديمة.</li>
</ul>
<h2>كيف ترصد زخة شهب</h2>
<p>ابعد عن أضواء المدينة قدر ما تستطيع، واترك عينك 20 إلى 30 دقيقة حتى تتأقلم مع الظلام، ثم انظر إلى المنطقة الواسعة حول نقطة انطلاق الشهب. لا تحتاج تلسكوبًا ولا منظارًا: المجال الأوسع للعين أفضل من التكبير، وأفضل وقت عادة بعد منتصف الليل حتى الفجر.</p>
<h2>سلامة الرصد</h2>
<p>لا يُنظر إلى الشمس بالعين المجردة في أي كسوف جزئي أو حلقي، ولا عبر منظار أو تلسكوب بلا فلتر شمسي أمام العدسة. النظارات المعتمدة للكسوف وحدها هي الآمنة، والنظارات الشمسية العادية لا تكفي.</p>
<p class="astro-line">صفحات مرتبطة: <a href="meteors.html">زخات الشهب 2026 و2027</a> · <a href="eclipses.html">الكسوف والخسوف في 2026</a> · <a href="moon.html">أطوار القمر</a> · <a href="astronomy.html">الفلك</a></p>
<h2>المصادر</h2>
<ul class="sources">
<li><a href="{esc(AST["eclipse_source"]["url"])}" target="_blank" rel="noopener nofollow">{esc(AST["eclipse_source"]["name"])}</a></li>
<li><a href="{esc(AST["shower_source"]["url"])}" target="_blank" rel="noopener nofollow">{esc(AST["shower_source"]["name"])}</a></li>
</ul>
{disclaimer()}"""


def eclipses_body():
    rows = "".join(
        f'<tr><td>{esc(ar_iso(e["date"]))}</td><td>{esc(e["type"])}</td><td>{esc(e["note"])}</td></tr>'
        for e in AST["eclipses2026"])
    return f"""{crumbs([("الرئيسية", "index.html"), ("عالم الفلك والأبراج", "astro.html"), ("الكسوف والخسوف", None)])}
<h1 class="astro-h1">الكسوف والخسوف في 2026</h1>
<p class="astro-lead">أربعة أحداث في 2026: كسوفان للشمس وخسوفان للقمر، بالتواريخ المعتمدة في جداول وكالة ناسا.</p>
<div class="tablewrap"><table class="atable"><thead><tr><th>التاريخ</th><th>الحدث</th><th>ملاحظة</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="astro-line">المصدر: <a href="{esc(AST["eclipse_source"]["url"])}" target="_blank" rel="noopener nofollow">{esc(AST["eclipse_source"]["name"])}</a></p>
<h2>الفرق بين الكسوف والخسوف</h2>
<p>الكسوف يحدث عندما يمر القمر بين الأرض والشمس فيحجب ضوءها عن منطقة على الأرض، ويكون كليًا أو حلقيًا أو جزئيًا. الخسوف يحدث عندما تدخل الأرض بين الشمس والقمر فيقع القمر في ظل الأرض، ويكون كليًا أو جزئيًا.</p>
<p class="warn-line">تحذير السلامة: لا يُنظر إلى الشمس بالعين المجردة في أي كسوف جزئي أو حلقي. استخدم نظارات كسوف معتمدة فقط.</p>
{disclaimer()}"""


def meteors_body():
    rows = "".join(
        f'<tr><td>{esc(s["name"])}</td><td>{esc(ar_iso(s["peak"]))}</td>'
        f'<td>{esc(ar_iso(s["from"]))} — {esc(ar_iso(s["to"]))}</td>'
        f'<td>{s["rate"]}</td><td>{esc(s["note"])}</td></tr>' for s in AST["showers"])
    return f"""{crumbs([("الرئيسية", "index.html"), ("عالم الفلك والأبراج", "astro.html"), ("زخات الشهب", None)])}
<h1 class="astro-h1">زخات الشهب 2026 و2027</h1>
<p class="astro-lead">مواعيد ذروة الزخات الرئيسية ونطاق ظهورها والمعدل المتوقع في الساعة تحت سماء مظلمة، بالتواريخ المنشورة في تقويم مرصد غرينتش الملكي.</p>
<div class="tablewrap"><table class="atable"><thead><tr><th>الزخة</th><th>ذروتها</th><th>فترة النشاط</th><th>معدل/ساعة</th><th>ملاحظة</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="astro-line">المصدر: <a href="{esc(AST["shower_source"]["url"])}" target="_blank" rel="noopener nofollow">{esc(AST["shower_source"]["name"])}</a></p>
<h2>كيف تراقب زخة شهب</h2>
<p>ابعد عن إضاءة المدينة واتجه إلى مكان مفتوح. اترك عينك ربع ساعة حتى تتأقلم مع الظلام، ثم انظر إلى السماء كاملة لا إلى نقطة واحدة. لا تحتاج تلسكوبًا، والعين المجردة أفضل. أفضل وقت عادة بعد منتصف الليل حتى قبل الفجر.</p>
{disclaimer()}"""


PLANET_FACTS = {"عطارد": (4879, 57.9), "الزهرة": (12104, 108.2), "الأرض": (12756, 149.6),
                "المريخ": (6792, 228.0), "المشتري": (142984, 778.5), "زحل": (120536, 1432.0),
                "أورانوس": (51118, 2867.0), "نبتون": (49528, 4515.0)}


def astronomy_body(d):
    planet_rows = "".join(
        f'<tr><td>{esc(p["name"])}</td><td>{PLANET_FACTS[p["name"]][0]:,}</td>'
        f'<td>{PLANET_FACTS[p["name"]][1]}</td><td>{esc(p["note"])}</td></tr>'
        for p in AST["planets"] if p["name"] in PLANET_FACTS)
    ph, age = moon_phase(d)
    planets = "".join(f'<li><b>{esc(p["name"])}</b> — {esc(p["note"])}</li>' for p in AST["planets"])
    phases = "".join(f'<tr><td>{esc(p["name"])}</td><td>{esc(p["note"])}</td></tr>'
                     for p in AST["moon_phases"])
    return f"""{crumbs([("الرئيسية", "index.html"), ("عالم الفلك والأبراج", "astro.html"), ("الفلك", None)])}
<h1 class="astro-h1">الفلك: الكواكب والنجوم والمجرات</h1>
<p class="astro-lead">هذا القسم للفلك الحقيقي لا للتنجيم: كواكب المجموعة الشمسية، والنجوم والمجرات، وأطوار القمر، والكسوف وزخات الشهب بمواعيدها العلمية.</p>
<h2>المجموعة الشمسية</h2>
<div class="tablewrap"><table class="atable"><thead><tr><th>الكوكب</th><th>القطر (كم)</th><th>المسافة من الشمس (مليون كم)</th><th>ملاحظة</th></tr></thead><tbody>{planet_rows}</tbody></table></div>
<p class="astro-line">الأقطار والمسافات من <a href="https://nssdc.gsfc.nasa.gov/planetary/factsheet/" target="_blank" rel="noopener nofollow">NASA — Planetary Fact Sheet (Metric)</a>. المسافة هي المتوسط إلى الشمس، والقطر بالمقياس المتري.</p>
<ul class="planets">{planets}</ul>
<h2>النجوم والمجرات</h2>
<p>الشمس نجم عادي في مجرة درب التبانة، وهي مجرة حلزونية تضم مئات المليارات من النجوم. تبعد الشمس عن مركز المجرة نحو 26 ألف سنة ضوئية، وتدور حوله دورة كاملة في مئات الملايين من السنين. السنة الضوئية وحدة قياس للمسافات الشاسعة بين النجوم لا للزمن.</p>
<p>تتشكل النجوم من سحب غاز وغبار، وتقضي معظم عمرها في اندماج الهيدروجين إلى هيليوم في قلبها. النجوم الأثقل تنتهي انفجارًا عظيمًا، والنجوم القريبة من كتلة الشمس تنتهي أقزامًا بيضاء بعد مرحلة العملاق الأحمر.</p>
<h2>أطوار القمر</h2>
<p>اليوم القمري هو {esc(ph)}، وعمر القمر نحو {age} يومًا من شهر قمري يبلغ 29.53 يومًا.</p>
<div class="tablewrap"><table class="atable"><thead><tr><th>الطور</th><th>الوصف</th></tr></thead><tbody>{phases}</tbody></table></div>
<h2>الأحداث الفلكية</h2>
<ul class="links-list">
<li><a href="eclipses.html">الكسوف والخسوف في 2026</a></li>
<li><a href="meteors.html">زخات الشهب 2026 و2027</a></li>
<li><a href="calendar.html">الأحداث الفلكية القادمة</a></li>
<li><a href="moon.html">أطوار القمر في العلم والتنجيم</a></li>
</ul>
<p class="astro-line">أخبار الوكالات الفضائية تُنشر كأخبار عادية بمصادرها وتظهر في <a href="index.html">الصفحة الرئيسية</a>.</p>
{disclaimer()}"""


AST_PLANETS = [
 {"name": "الشمس", "astro": "الذات والهوية", "meaning": "يُقال إنها تمثل الشخصية الظاهرة والحيوية والرغبة في التقدير."},
 {"name": "القمر", "astro": "المشاعر والأمان", "meaning": "تُنسب إليها الحاجة العاطفية والحدس والعلاقة بالبيت والأم."},
 {"name": "عطارد", "astro": "التفكير والتواصل", "meaning": "يُربط بالكلام والكتابة والتعلّم والحركة اليومية."},
 {"name": "الزهرة", "astro": "الحب والجمال", "meaning": "تُربط بالميل العاطفي والذوق والقيم والمال المكتسب."},
 {"name": "المريخ", "astro": "الطاقة والاندفاع", "meaning": "يُربط بالشجاعة والغضب والقدرة على المواجهة والبدء."},
 {"name": "المشتري", "astro": "التوسع والحظ", "meaning": "يُربط بالنمو والمعرفة والسفر والفرص الكبيرة."},
 {"name": "زحل", "astro": "الحدود والمسؤولية", "meaning": "يُربط بالانضباط والصبر والالتزام ونتائج الجهد الطويل."},
 {"name": "أورانوس", "astro": "التغيير المفاجئ", "meaning": "يُربط بالتمرد والابتكار والتحولات غير المتوقعة."},
 {"name": "نبتون", "astro": "الخيال والحدس", "meaning": "يُربط بالأحلام والفنون والحساسية المفرطة."},
 {"name": "بلوتو", "astro": "التحول العميق", "meaning": "يُربط بالسلطة والتجدد والانقلابات الكبيرة في الحياة."},
]


def planets_astro_body():
    rows = "".join(f'<tr><td>{esc(p["name"])}</td><td>{esc(p["astro"])}</td><td>{esc(p["meaning"])}</td></tr>'
                   for p in AST_PLANETS)
    return f"""{crumbs([("الرئيسية", "index.html"), ("عالم الفلك والأبراج", "astro.html"), ("الكواكب في التنجيم", None)])}
<h1 class="astro-h1">الكواكب في التنجيم ودلالاتها</h1>
<p class="astro-lead">في التنجيم تُنسب دلالات إلى الأجرام لا علاقة لها بعلم الفلك، وهي جزء من المعتقدات الفلكية الشائعة ويُنشر هنا للترفيه. للفلك الحقيقي <a href="astronomy.html">اذهب إلى قسم الفلك</a>.</p>
<div class="tablewrap"><table class="atable"><thead><tr><th>الجرم</th><th>دلالته في التنجيم</th><th>ما يُقال عنه</th></tr></thead><tbody>{rows}</tbody></table></div>
{disclaimer()}"""


def chinese_body():
    rows = "".join(f'<tr><td>{esc(c["animal"])}</td><td>{esc(c["years"])}</td></tr>' for c in AST["chinese"])
    return f"""{crumbs([("الرئيسية", "index.html"), ("عالم الفلك والأبراج", "astro.html"), ("الأبراج الصينية", None)])}
<h1 class="astro-h1">الأبراج الصينية</h1>
<p class="astro-lead">دورة من 12 حيوانًا تتكرر كل 12 سنة، ولكل سنة حيوانها. السنة الصينية تبدأ مع أول قمر جديد في نهاية يناير أو فبراير، لا في أول يناير.</p>
<div class="tablewrap"><table class="atable"><thead><tr><th>الحيوان</th><th>سنواته الميلادية</th></tr></thead><tbody>{rows}</tbody></table></div>
<p class="astro-line">2026 هو عام الحصان في التقويم الصيني.</p>
<h2>كيف تعرف حيوان سنتك</h2>
<p>الحيوان يتغير مع بداية السنة الصينية عند أول قمر جديد في نهاية يناير أو فبراير، لا في أول يناير. فمن وُلد في يناير أو في النصف الأول من فبراير قد ينتمي إلى حيوان السنة السابقة، ويلزمه التأكد من تاريخ رأس السنة الصينية في سنة ميلاده.</p>
<p>قاعدة الحساب: اطرح 4 من سنة الميلاد ثم اقسم الناتج على 12، والباقي يدل على الحيوان بالترتيب من الفأر (0) إلى الخنزير (11). مثال: 2026 − 4 = 2022، والباقي من قسمتها على 12 هو 6، وهو الحصان.</p>
<h2>لماذا سنتان لكل حيوان</h2>
<p>لكل حيوان سنة واحدة كل 12 عامًا، ولهذا يعرض الجدول سنة قريبة وسنة في الدورة التالية لكل حيوان. والسنة الصينية سنة قمرية، ولهذا يقع أولها في تاريخ مختلف من السنة الميلادية في كل مرة.</p>
<p class="astro-line">صفحات مرتبطة: <a href="compatibility.html">التوافق بين الأبراج</a> · <a href="astro.html">عالم الفلك والأبراج</a> · <a href="calendar.html">الأحداث الفلكية القادمة</a></p>
{disclaimer()}"""


def moon_body(d):
    ph, age = moon_phase(d)
    rows = "".join(f'<tr><td>{esc(p["name"])}</td><td>{esc(p["note"])}</td></tr>' for p in AST["moon_phases"])
    return f"""{crumbs([("الرئيسية", "index.html"), ("عالم الفلك والأبراج", "astro.html"), ("أطوار القمر", None)])}
<h1 class="astro-h1">أطوار القمر: في العلم وفي التنجيم</h1>
<p class="astro-lead">القمر اليوم في طور {esc(ph)} وعمره نحو {age} يومًا. الأطوار ظاهرة فلكية حقيقية سببها موقع القمر بين الأرض والشمس، أما الدلالات المنسوبة إليها في التنجيم فهي معتقدات شائعة.</p>
<div class="tablewrap"><table class="atable"><thead><tr><th>الطور</th><th>الوصف الفلكي</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>الشهر القمري</h2>
<p>يستغرق الشهر القمري 29.53 يومًا تقريبًا بين محاقين، وهو أقصر من الشهر الميلادي، ولذلك يقع أحيانًا بدران في شهر ميلادي واحد، ويُسمى الثاني القمر الأزرق.</p>
<h2>دلالات الأطوار في التنجيم</h2>
<p>يُقال إن المحاق وقت للتخطيط والبدايات، والهلال المتزايد وقت للدفع إلى الأمام، والتربيع الأول وقت القرار، والبدر وقت الذروة والظهور، والأحدب المتناقص وقت التنظيم، والتربيع الأخير وقت المراجعة، والهلال المتناقص وقت التخلي عن ما انتهى. هذه دلالات معتقدة لا علمية.</p>
{disclaimer()}"""


def elements_detail():
    """محتوى صفحات العناصر الأربعة كاملًا داخل صفحة التوافق (قرار محمود 18 ديسمبر)."""
    out = []
    for e in ELEMENTS:
        signs = " · ".join(f'<a href="burj-{BY_SLUG[k]["slug"]}.html">{esc(BY_SLUG[k]["name"])}</a>'
                           for k in e["signs"])
        rels = "".join(f'<li><b>{esc(EL_BY[k]["name"])}:</b> {esc(v)}</li>' for k, v in e["with"].items())
        out.append(f'<div class="cbox"><h3>{esc(e["name"])}</h3>'
                   f'<p>{esc(e["desc"])}</p>'
                   f'<p class="astro-line">أبراجه: {signs}</p>'
                   f'<ul>{rels}</ul></div>')
    return '<div class="cgrid">' + "".join(out) + '</div>'


def compatibility_body():
    head = "".join(f"<th>{esc(s['name'])}</th>" for s in SIGNS)
    rows = []
    for a in SIGNS:
        cells = []
        for b in SIGNS:
            if a["slug"] == b["slug"]:
                cells.append('<td class="self">—</td>')
                continue
            # المصفوفة متناظرة: عند اختلاف تصنيف الطرفين لبعضهما نعرض الأشد
            say = lambda x, y: ("hard" if y["name"] in x["hard"] else
                                "best" if y["name"] in x["best"] else
                                "good" if y["name"] in x["good"] else "mid")
            pair = {say(a, b), say(b, a)}
            lvl = ("hard" if "hard" in pair else "best" if "best" in pair
                   else "good" if "good" in pair else "mid")
            cells.append({"hard": '<td class="c-hard">مجهود</td>',
                          "best": '<td class="c-best">ممتاز</td>',
                          "good": '<td class="c-good">جيد</td>',
                          "mid": '<td class="c-mid">عادي</td>'}[lvl])
        rows.append(f'<tr><th>{esc(a["name"])}</th>{"".join(cells)}</tr>')
    return f"""{crumbs([("الرئيسية", "index.html"), ("عالم الفلك والأبراج", "astro.html"), ("التوافق", None)])}
<h1 class="astro-h1">التوافق بين الأبراج</h1>
<p class="astro-lead">جدول التوافق كما يُذكر في المعتقدات الفلكية الشائعة: الأبراج من نفس العنصر أو العناصر المتوافقة تُعدّ أسهل في العلاقة، والمتقابلة تحتاج مجهودًا أكبر. هذا تصنيف ترفيهي لا حكم على أي علاقة حقيقية.</p>
<div class="tablewrap"><table class="atable compat"><thead><tr><th>البرج</th>{head}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<div class="legend"><span class="c-best">ممتاز</span><span class="c-good">جيد</span><span class="c-mid">عادي</span><span class="c-hard">يحتاج مجهودًا</span></div>
<p class="astro-line">المصفوفة متناظرة: تصنيف الحمل للسرطان هو تصنيف السرطان للحمل. وحيث كانت قوائم الأبراج في المصدر مختلفة في الاتجاهين، نعرض التصنيف الأشد من الاثنين.</p>
<h2>قاعدة العناصر</h2>
<p>النار تتفق مع الهواء لأن الهواء يغذيها، والتراب يتفق مع الماء لأن الماء يخصب التراب. النار مع الماء والنار مع التراب علاقات تحتاج صبرًا، والهواء مع الماء يحتاج ترجمة دائمة بين الفكر والشعور.</p>
<div class="egrid">{"".join(f'<a class="ecard" href="element-{e["slug"]}.html"><b>{esc(e["name"])}</b><span>{esc(e["short"])}</span></a>' for e in ELEMENTS)}</div>
<div class="sec-title"><h2>العناصر الأربعة بالتفصيل</h2></div>
{elements_detail()}
{disclaimer()}"""


def daily_name(d):
    return f"horoscope-{d.isoformat()}.html"


def _teaser(t, n=12):
    w = (t or "").split()
    return " ".join(w[:n]) + ("…" if len(w) > n else "")


def daily_body(d):
    rows = []
    for sg in SIGNS:
        o = outlook(sg, d)
        rows.append(f'<tr><td><a href="burj-{sg["slug"]}.html">برج {esc(sg["name"])}</a></td>'
                    f'<td>{o["energy"]}/5</td><td>{esc(_teaser(o["gen"]))}</td>'
                    f'<td><a href="burj-{sg["slug"]}.html">التوقع الكامل</a></td></tr>')
    ph, age = moon_phase(d)
    prev = d - timedelta(days=1)
    return f"""{crumbs([("الرئيسية", "index.html"), ("عالم الفلك والأبراج", "astro.html"), ("حظك اليوم", None)])}
<h1 class="astro-h1">حظك اليوم – {esc(ar_day(d))}</h1>
<p class="astro-sub">توقعات الأبراج الاثني عشر لليوم {esc(ar_day(d))} · القمر: {esc(ph)}</p>
<p class="astro-lead">هذه صفحة مختصرة: سطر لكل برج، والتوقع الكامل لكل برج — الحب والعمل والمال والأسبوع والشهر — في صفحة برجه نفسها. الصفحة تُبنى كل يوم من نفس مصدر التوقعات الذي تُبنى منه صفحات الأبراج.</p>
{disclaimer()}
<div class="tablewrap"><table class="atable"><thead><tr><th>البرج</th><th>الطاقة</th><th>ملخص اليوم</th><th>التوقع الكامل</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>
<div class="hz">
<div class="hz-head"><h2>روابط سريعة</h2></div>
<p><a class="more" href="astro.html">كل الأبراج والتوقعات</a> · <a class="more" href="compatibility.html">التوافق بين الأبراج</a> · <a class="more" href="moon.html">أطوار القمر</a> · <a class="more" href="astronomy.html">الفلك الحقيقي</a></p>
<p class="astro-line">حظك أمس: <a href="{daily_name(prev)}">{esc(ar_day(prev))}</a></p>
</div>"""


def daily_head(d):
    url = f"{SITE}/{daily_name(d)}"
    return {"@context": "https://schema.org", "@type": "NewsArticle",
            "mainEntityOfPage": {"@type": "WebPage", "@id": url},
            "url": url,
            "headline": f"حظك اليوم – {ar_day(d)}",
            "description": f"توقعات الأبراج الاثني عشر ليوم {ar_day(d)} في الحب والعمل والمال والحالة العامة.",
            "image": [f"{SITE}/favicon.png"],
            "datePublished": f"{d.isoformat()}T05:00:00+02:00",
            "dateModified": f"{d.isoformat()}T05:00:00+02:00",
            "inLanguage": "ar",
            "articleSection": "الأبراج",
            "isAccessibleForFree": True,
            "author": [{"@type": "Organization", "name": "هلا بالخليج",
                        "url": f"{SITE}/editorial.html"}],
            "publisher": {"@type": "NewsMediaOrganization", "name": "هلا بالخليج",
                          "url": SITE + "/",
                          "logo": {"@type": "ImageObject", "url": f"{SITE}/favicon.png",
                                   "width": 1200, "height": 1200, **B.LOGO_RIGHTS}}}


def build(articles, breaking=""):
    d = today()
    pages = []
    def write(name, title, desc, body, ld=None, canonical=None):
        with open(os.path.join(HERE, name), "w", encoding="utf-8") as f:
            f.write(page(title, desc, name, body, ld, breaking, canonical=canonical))
        pages.append(name)

    for s in SIGNS:
        el = EL_BY[s["element"]]
        ld = {"@context": "https://schema.org", "@type": "WebPage",
              "@id": f"{SITE}/burj-{s['slug']}.html#page",
              "url": f"{SITE}/burj-{s['slug']}.html",
              "name": f"برج {s['name']} — الصفات والتوافق وتوقعات اليوم",
              "description": f"برج {s['name']} ({s['dates']}): الصفات ونقاط القوة والضعف والتوافق وتوقعات اليوم والأسبوع والشهر.",
              "inLanguage": "ar",
              "isPartOf": {"@id": SITE + "/#website"},
              "about": [{"@type": "Thing", "name": f"برج {s['name']}"},
                        {"@type": "Thing", "name": el["name"]}],
              "publisher": {"@id": SITE + "/#organization"}}
        write(f"burj-{s['slug']}.html",
              f"برج {s['name']} — الصفات والتوافق وتوقعات اليوم | هلا بالخليج",
              f"برج {s['name']} ({s['dates']}): الصفات وقوة الشخصية والتوافق مع بقية الأبراج وتوقعات اليوم والأسبوع والشهر.",
              sign_body(s, d), ld)
    for e in ELEMENTS:
        ld = {"@context": "https://schema.org", "@type": "CollectionPage",
              "@id": f"{SITE}/element-{e['slug']}.html#page",
              "url": f"{SITE}/element-{e['slug']}.html",
              "name": e["name"], "description": e["desc"], "inLanguage": "ar",
              "isPartOf": {"@id": SITE + "/#website"},
              "mainEntity": {"@type": "ItemList", "numberOfItems": len(e["signs"]),
                             "itemListElement": [
                                 {"@type": "ListItem", "position": i + 1,
                                  "url": f"{SITE}/burj-{k}.html",
                                  "name": BY_SLUG[k]["name"]} for i, k in enumerate(e["signs"])]},
              "publisher": {"@id": SITE + "/#organization"}}
        write(f"element-{e['slug']}.html",
              f"{e['name']} — {e['short']} | هلا بالخليج",
              f"{e['name']}: {e['short']}، وصفاتها وعلاقتها ببقية العناصر في التنجيم.", element_body(e), ld,
              canonical="compatibility.html")

    write("astro.html", "عالم الفلك والأبراج — توقعات اليوم والتوافق | هلا بالخليج",
          "توقعات الأبراج اليومية والأسبوعية والشهرية، صفات الأبراج والتوافق والعناصر الأربعة، وقسم للفلك الحقيقي.",
          hub_body(d),
          {"@context": "https://schema.org", "@type": "CollectionPage",
           "@id": f"{SITE}/astro.html#page", "url": f"{SITE}/astro.html",
           "name": "عالم الفلك والأبراج", "inLanguage": "ar",
           "isPartOf": {"@id": SITE + "/#website"},
           "publisher": {"@id": SITE + "/#organization"}})
    write("astronomy.html", "الفلك: الكواكب والنجوم والمجرات | هلا بالخليج",
          "الفلك الحقيقي: كواكب المجموعة الشمسية والنجوم والمجرات وأطوار القمر والكسوف وزخات الشهب.",
          astronomy_body(d))
    write("eclipses.html", "الكسوف والخسوف في 2026 — المواعيد | هلا بالخليج",
          "مواعيد الكسوف والخسوف في 2026 بالتواريخ المعتمدة عند ناسا: نوعه وتاريخه وأين يُرى، ولماذا يحدث كسوف الشمس وخسوف القمر.", eclipses_body())
    write("meteors.html", "زخات الشهب 2026 و2027 — مواعيد الذروة | هلا بالخليج",
          "مواعيد ذروة زخات الشهب في 2026 و2027 ونطاق ظهورها ومعدلها في الساعة، وكيف ترصدها بالعين بدون تلسكوب.", meteors_body())
    write("calendar.html", "الأحداث الفلكية القادمة — مواعيد مؤكدة | هلا بالخليج",
          "أقرب الأحداث الفلكية القادمة: كسوف وخسوف وزخات شهب، بتواريخ من مصادر علمية.", calendar_body(d))
    write("moon.html", "أطوار القمر في العلم والتنجيم | هلا بالخليج",
          "أطوار القمر الثمانية ووصفها الفلكي ودلالاتها في التنجيم، مع طور القمر اليوم.", moon_body(d))
    write("planets.html", "الكواكب في التنجيم ودلالاتها | هلا بالخليج",
          "دلالات الشمس والقمر والكواكب في التنجيم كما تُذكر في المعتقدات الفلكية الشائعة.",
          planets_astro_body())
    write("chinese.html", "الأبراج الصينية — 12 حيوانًا وسنواتها | هلا بالخليج",
          "الأبراج الصينية الاثنا عشر وسنواتها الميلادية، ودورة الـ12 سنة وصفات كل حيوان وبرجه المقابل في التنجيم الغربي.", chinese_body())
    write("compatibility.html", "التوافق بين الأبراج — جدول كامل | هلا بالخليج",
          "جدول التوافق بين الأبراج الاثني عشر: ممتاز وجيد وعادي ويحتاج مجهودًا، وقاعدة العناصر.",
          compatibility_body())

    # حظك اليوم: صفحة جديدة كل يوم، وتبقى آخر 7 أيام فقط
    write(daily_name(d), f"حظك اليوم – {ar_day(d)} | هلا بالخليج",
          f"توقعات الأبراج الاثني عشر ليوم {ar_day(d)}: الحب والعلاقات والعمل والمال والحالة العامة.",
          daily_body(d), daily_head(d))
    for back in range(1, 7):
        dd = d - timedelta(days=back)
        if os.path.exists(os.path.join(HERE, daily_name(dd))):
            pages.append(daily_name(dd))
    # تنظيف: أي رابط لصفحة حظك غير موجودة يتحول لصفحة القسم
    import re as _re, glob as _glob
    missing = set()
    for f in _glob.glob(os.path.join(HERE, "horoscope-*.html")):
        pass
    existing = {os.path.basename(x) for x in _glob.glob(os.path.join(HERE, "horoscope-*.html"))}
    for f in _glob.glob(os.path.join(HERE, "*.html")):
        h = open(f, encoding="utf-8").read()
        def fix(m):
            name = m.group(1)
            return m.group(0) if name in existing else 'href="astro.html"'
        nh = _re.sub(r'href="(horoscope-\d{4}-\d{2}-\d{2}\.html)"', fix, h)
        if nh != h:
            open(f, "w", encoding="utf-8").write(nh)
            missing.add(os.path.basename(f))
    cutoff = d - timedelta(days=7)
    for f in os.listdir(HERE):
        if f.startswith("horoscope-") and f.endswith(".html"):
            try:
                fd = datetime.strptime(f[10:20], "%Y-%m-%d").date()
            except ValueError:
                continue
            if fd < cutoff:
                os.remove(os.path.join(HERE, f))
    return pages
