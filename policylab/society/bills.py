"""Local proposal -> complete, bounded rules or an explicit capability gap."""
from dataclasses import dataclass
from decimal import Decimal
from functools import lru_cache
import re
from contextlib import closing

from ..state.library import connect, LANDING
from ..state.policy import BASE, RULES
from ..state.drafts import PATTERNS as MONTHLY

EXAMPLE = "Запретить компаниям владеть более чем 100 жилыми объектами в пределах штата."


@dataclass(frozen=True)
class Instrument:
    label: str
    domain: str
    unit: str
    minimum: int
    maximum: int
    base: int | None
    mechanism: str
    groups: tuple
    sources: tuple


CATALOG = {
    "crosscheck": Instrument("Сверка доходов и закупок","justice","%",0,100,None,
        "Сопоставлять сведения о зарплатах, налогах и контрактах. Дополнительные сигналы конкурируют за общий бюджет проверок.",
        ("Работники","Предприятия","Аудиторы"),(("2-3-103","Проверить полномочия аудитора"),)),
    "debar": Instrument("Отстранение подрядчика от закупок","justice","лет",0,50,None,
        "После доказанного отката исключить поставщика из новых государственных закупок на указанный срок со следующего года.",
        ("Подрядчики","Казна","Конкуренты"),(("18-8-404","Проверить нормы о злоупотреблении полномочиями"),)),
    "business": Instrument("Налог на прибыль компаний","tax","%",0,3000,BASE.business,
        "Начислять на прибыль производственных компаний с начала года. Сверять налог помесячно.",
        ("Предприниматели","Работники","Казна"),(("39-22-301","Налогообложение корпораций"),)),
    "sharing": Instrument("Доля работников в прибыли","work","%",0,10000,BASE.sharing,
        "Делить указанную долю положительной прибыли после налога между работниками предприятия в каждом месяце.",
        ("Работники","Владельцы компаний"),(("39-22-301","Проверить определение прибыли компании"),)),
    "hiring": Instrument("Субсидия за рабочее место","budget","$/мес.",0,1500,BASE.hiring,
        "Платить небольшим предприятиям со штатом до 10 человек за каждое занятое место в каждом месяце.",
        ("Малый бизнес","Работники","Казна"),(("39-22-301","Проверить налоговый режим получателя"),)),
    "oversight": Instrument("Работа по выявлению нарушений","justice","%",0,100,None,
        "Изменить вероятность появления сигнала о нарушении. Для проверки ещё нужны деньги и доказательства.",
        ("Пострадавшие","Жители","Выборные лица"),(("2-3-103","Полномочия аудитора"),("18-8-404","Злоупотребление полномочиями"))),
    "audit": Instrument("Расходы на расследования","justice","$/чел. в год",0,500,None,
        "Зарезервировать из доступных поступлений сумму на жителя. Одна проверка стоит $1 500. Списываются только выполненные проверки.",
        ("Жители","Аудиторы","Казна"),(("2-3-103","Полномочия аудитора"),("18-8-407","Присвоение публичного имущества"))),
    "fine": Instrument("Штраф за незаконное обогащение","justice","%",0,500,None,
        "При доказанном нарушении вернуть деньги и взыскать штраф с доступного остатка семьи. Процент считается от суммы нарушения.",
        ("Пострадавшие","Нарушители","Казна"),(("18-4-401","Имущественные нарушения"),("18-1.3-603","Возмещение ущерба"))),
    "ban": Instrument("Отстранение за коррупцию","justice","лет",0,50,None,
        "После доказанного присвоения или взятки лишить должности и исключить из кандидатов на указанный срок.",
        ("Выборные лица","Избиратели"),(("18-8-404","Злоупотребление полномочиями"),("18-8-407","Присвоение публичного имущества"))),
    "cap": Instrument("Лимит жилья на компанию", "housing", "объектов", 0, 1000000, None,
        "Суммировать квартиры каждого прямого владельца по всему штату. Сверх лимита сначала предложить выкуп жильцу, затем кооперативу при наличии средств. Непроданные объекты остаются у собственника. После срока взимается до $1 200 за лишний объект в год. Договоры сохраняются.",
        ("Арендаторы", "Корпорации", "Ипотечные кредиторы", "Кооператив"),
        (("7-103-102","Полномочия корпорации по приобретению и владению имуществом"),
         ("38-35-109","Регистрация документов о переходе прав"),
         ("38-12-502","Определения в сфере найма жилья"),
         ("Art. II §15","Проверить имущественные гарантии при обязательной продаже"),
         ("Art. II §25","Проверить процедуру уведомления и обжалования"))),
    "rent_growth": Instrument("Потолок роста аренды", "housing", "% в год", 0, 10000, None,
        "Ограничить ежегодное повышение действующей аренды. Начальная ставка по новому договору остаётся рыночной.",
        ("Арендаторы", "Арендодатели", "Корпорации"),
        (("38-12-702","Периодичность пересмотра платы"),
         ("38-12-301","Разграничение местных и штатных мер"))),
    "rent_aid": Instrument("Компенсация аренды", "housing", "$/мес. на семью", 1, 3000, 0,
        "Выплатить семье из бюджета часть годовой аренды сверх заданной доли дохода до налогов. "
        "Предел равен 12 месячным лимитам. Договор проверяется до сделок с жильём. При нехватке средств выплату сокращают.",
        ("Арендаторы","Бюджет штата","Налогоплательщики"),
        (("38-12-502","Проверить понятия найма жилья"),("26-2-104","Сопоставить с программами социальной помощи"))),
    "wage": Instrument("Минимальная ставка", "work", "$/ч", 0, 5000, BASE.wage,
        "Применить к оплате работающих в годовом расчёте при 1 800 часах. Более дорогой найм снижает вероятность занятости.",
        ("Работники", "Работодатели", "Профсоюз"), (("Art. XVIII §15","Проверить конституционный минимум и индексацию"),)),
    "income": Instrument("Подоходный налог", "tax", "%", 0, 2000, BASE.income,
        "Взимать с семейного дохода сверх вычета $15 600 за взрослого в год. Зачислить в бюджет.",
        ("Работники", "Собственники", "Бюджет штата"), (("39-22-104","Налог на доходы физических лиц"),)),
    "inherit": Instrument("Налог на наследство", "estate", "%", 0, 6000, 0,
        "Удержать долю положительной чистой суммы при переходе имущества между семьями. Совместное имущество внутри семьи не облагается.",
        ("Наследники", "Собственники", "Бюджет штата"),
        (("15-11-102","Доля супруга"),("15-11-103","Другие наследники"),
         ("39-23.5-103","Проверить действующие правила налогообложения наследственной массы"))),
    "campaign": Instrument("Лимит расходов на агитацию", "election", "$", 0, 10000000, None,
        "Ограничить бюджет агитации каждой группы со следующих выборов. Лоббирование и редакционное мнение учитываются отдельно.",
        ("Избиратели", "Партии", "Корпорации", "Профсоюз", "СМИ"),
        (("1-45-103","Проверить категории участников и расходов"),("Art. XXVIII §3","Отличать лимиты взносов от независимых расходов"))),
}
for key, label, people, limit in (("child","Выплата на ребёнка","Семьи с детьми",1500),
                                   ("senior","Выплата с 65 лет","Пенсионеры",3000),
                                   ("dividend","Выплата каждому жителю","Жители",3000)):
    CATALOG[key] = Instrument(label, "budget", "$/мес.", 0, limit, 0,
        "Выплатить из бюджета 12 месячных сумм на каждого получателя с учётом возраста в расчётном году.",
        (people,"Бюджет штата","Налогоплательщики"), (("26-2-104","Сопоставить с программами социальной помощи"),))

# Complete clauses only. Additional unknown words, scope or timing may alter legal meaning.
ACTOR = r"(?:компани(?:и|ям|й|я)|корпораци(?:и|ям|й|я)|фирм(?:е|ам|ы|а)?|юрлицам|юридическим лицам|предприятиям)"
UNIT = r"(?:жилы(?:х|ми|м|е) (?:объект\w*|дом\w*|помещени\w*|единиц\w*)|квартир\w*|домами|домов|объект\w* (?:жилья|жилой недвижимости)|единиц\w* жилья)"
EN_UNITS = r"(?:residential (?:units?|propert(?:ies|y)|buildings?|homes?)|housing units?|homes?|houses?|apartments?)"
CAPS = (
    rf"{ACTOR} (?:запрещается|не разрешается) (?:владеть|иметь в собственности) (?:более(?: чем)?|больше(?: чем)?|свыше) # {UNIT}",
    rf"(?:запретить|запрет) (?:одной |каждой )?(?:компании|фирме|корпорации) (?:владение|владеть) (?:более(?: чем)?|больше(?: чем)?|свыше) # {UNIT}",
    rf"(?:установить )?(?:лимит|ограничение) (?:владения жильем|на владение жильем) (?:для )?(?:компаний|корпораций|фирм) (?:в |до )?# {UNIT}",
    rf"(?:не более|не больше|максимум) # {UNIT} (?:в собственности )?(?:у одной компании|у компании|у юридического лица)",
    rf"(?:no company|no corporation) (?:may|can|shall) own (?:more than|over) # {EN_UNITS}",
    rf"(?:запретить|запрет|запрещено) {ACTOR} (?:владеть|иметь(?: в собственности)?) (?:более(?: чем)?|больше(?: чем)?|свыше) # {UNIT}",
    rf"{ACTOR} (?:не могут|не вправе|запрещено|нельзя) владеть (?:более(?: чем)?|больше(?: чем)?|свыше) # {UNIT}",
    rf"{ACTOR} (?:могут |может |разрешено )?(?:владеть|иметь) (?:не более(?: чем)?|не больше(?: чем)?|максимум) # {UNIT}",
    rf"(?:ограничить|установить лимит на) (?:владение жильем|число квартир|количество жилых объектов) (?:для )?{ACTOR} (?:до |в )?#(?: {UNIT})?",
    rf"(?:лимит|не более|максимум) # {UNIT} (?:на|для) (?:одну )?(?:компанию|корпорацию|фирму|компании)",
    rf"(?:ban|prohibit|prevent|forbid) (?:companies|corporations|firms) (?:from owning|owning|to own) (?:more than|over) # {EN_UNITS}",
    rf"(?:companies|corporations|firms) (?:may not|cannot|must not|can't) own (?:more than|over) # {EN_UNITS}",
    rf"(?:limit|cap) (?:corporate (?:home |housing |residential property )?ownership|companies|corporations) (?:to|at) # {EN_UNITS}",
    rf"(?:cap|limit of|at most) # {EN_UNITS} per (?:company|corporation|firm)",
)
RATE = r"(?:установить |ввести |ограничить |повысить |снизить |установить потолок на |set |cap |raise |lower |limit )?(?:the )?"
TO = r"(?: до| на уровне| в размере| at| of| to| =)? "
USD = r"\$? ?#(?: ?(?:доллар(?:ов|а)?|usd|\$|dollars?))?"
MONTH = r"(?: (?:в месяц|ежемесячно|per month|monthly|a month)|/мес|/month)?"
PAY = r"(?:(?:ввести |установить )?(?:выплату |пособие )?|выплачивать |платить |pay |give )"
APPLICATIONS = dict(takeup=80,delay=1,capacity=150,documents=95)
RENT_AID = re.compile(
    r"(?:компенсировать аренду сверх|cover rent above) (\d+) ?% "
    r"(?:дохода семьи до|of household income up to) \$?(\d+) (?:в месяц|per month)"
    r"( по заявлению| on application)?")
PATTERNS = {
    "crosscheck": (RATE+r"(?:сверку доходов и закупок|cross-check rate)"+TO+r"# ?%",),
    "debar": (r"(?:отстранить подрядчиков от госзакупок на|exclude contractors from procurement for) # (?:лет|года?|years?)",),
    "business": (RATE+r"(?:налог на прибыль(?: компаний)?|корпоративный налог|corporate(?: income)? tax)"+TO+r"# ?%",),
    "sharing": (r"(?:платить|выплачивать|передавать) (?:сотрудникам|работникам) # ?% (?:чистой )?прибыли",
                r"(?:share|distribute) # ?% of (?:after-tax )?profits? (?:with|to) (?:employees|workers)"),
    "hiring": (RATE+r"(?:субсидию малому бизнесу|субсидия малому бизнесу|small business subsidy)"+TO+USD+r" (?:за работника|per worker) (?:в месяц|per month)",),
    "oversight": (RATE+r"(?:выявление нарушений|контроль нарушений|detection rate)"+TO+r"# ?%",),
    "audit": (RATE+r"(?:расходы на расследования|бюджет расследований|investigation budget)"+TO+USD+r" (?:на жителя в год|per resident per year)",),
    "fine": (RATE+r"(?:штраф за незаконное обогащение|illegal gain fine)"+TO+r"# ?%",),
    "ban": (RATE+r"(?:отстранение за коррупцию|corruption disqualification)(?: на| for| to)? # (?:лет|года?|years?)",),
    "cap": CAPS,
    "rent_growth": (RATE+r"(?:годовой )?(?:рост(?:а)? (?:аренды|арендной платы)|повышение аренды|rent(?:al)? (?:growth|increase|increases)(?: cap)?)"+TO+r"# ?%(?: в год| годовых| annually| per year)?",),
    "income": (RATE+r"(?:ндфл|подоходный налог|налог на доходы физических лиц|(?:personal )?income tax)"+TO+r"# ?%",),
    "inherit": (RATE+r"(?:налог на наследство|наследственный налог|inheritance tax|estate tax)"+TO+r"# ?%",),
    "wage": (RATE+r"(?:минимальн(?:ую|ая) (?:зарплат[уа]|ставк[уа]|оплат[ау] труда)|мрот|minimum wage|hourly wage floor)"+TO+USD+r"(?: в час|/ч|/час| per hour|/hour| an hour)?",),
    "campaign": (RATE+r"(?:расходы на агитацию|финансирование избирательных кампаний|лимит расходов на агитацию|campaign spending)"+TO+USD+r"(?: на группу| per group)?",),
}
for k, target in {
    "child": r"(?:на (?:каждого )?ребенка|каждому ребенку|детское пособие|пособие на ребенка|per child|for each child|child allowance)",
    "senior": r"(?:(?:каждому )?пенсионеру|пенсионерам|на пенсионера|per senior|each senior|senior allowance)",
    "dividend": r"(?:каждому (?:жителю|человеку)|всем жителям|на жителя|базовый доход|per resident|each resident|every resident|resident dividend)",
}.items():
    PATTERNS[k] = (PAY+target+TO+USD+MONTH, PAY+USD+MONTH+" "+target+MONTH)

TOPICS = (
    (r"коррупц|злоупотреблен|corruption","ban"), (r"хищен|преступ|расследован|investigation","audit"),
    (r"жил|квартир|недвижим|housing|residential|homes?|properties", "cap"),
    (r"аренд|rent", "rent_growth"), (r"налог|tax", "income"),
    (r"зарплат|труд|wage|worker", "wage"), (r"наслед|inherit|estate tax", "inherit"),
    (r"пенси|senior", "senior"), (r"ребен|дет|child", "child"),
    (r"выбор|кампани|агитац|campaign|election", "campaign"),
)
LOOKUP = {
    "оруж": "firearm", "медицин": "health care", "здравоохр": "health care", "страхов": "insurance",
    "образован": "education", "школ": "school", "эколог": "pollution", "выброс": "emissions",
    "миграц": "immigration", "воду": "water", "земл": "land", "выселен": "eviction",
    "профсоюз": "labor organization", "ипотек": "mortgage", "автомобил": "motor vehicle",
    "прибыл": "corporate income", "акци": "shares", "курени": "smoking",
}


# A search can be informative even where the annual simulation lacks a mechanism.
GAPS = (
    (r"\b(?:кроме|исключ\w*|льгот\w*|только|при условии|если|за исключением|except\w*|if|unless|excluding|only)\b",
     "Нет механизма отбора по этому условию или исключению. Необходимо определить, к кому относится исключение."),
    (r"дочерн|аффилир|бенефициар|subsidiar|beneficial owner|холдинг",
     "Нужны связи между юридическими лицами и конечными владельцами. Лимит сейчас проверяется для прямого собственника."),
    (r"конфискац|изъят|изъять|штраф(?! за незаконное обогащение)|санкци|(?<!illegal gain )fine\b|penalt",
     "Требуются правила санкций, взыскания и обжалования."),
    (r"муниципал|округ|по город|per (?:county|city)|в денвере|городе",
     "Нужна модель местной юрисдикции. Расчёт охватывает весь штат."),
    (r"(?:школ|образовани|school|education)",
     "Нужна модель образовательных учреждений, мест и расходов на обучение."),
    (r"(?:здравоохран|медицин|health care|hospital)",
     "Нужны медицинские учреждения, доступность услуг и расходы на лечение."),
    (r"(?:выброс|эколог|pollution|emission)",
     "Нужны данные о выбросах, источниках загрязнения и контроле их объёма."),
    (r"безвозмездн|в течение|через \d|начиная с|переходн|starting in|over \d+ years",
     "Заданный срок или способ передачи требует отдельного правила исполнения."),
)


def factor(key):
    return 100 if key in ("wage","rent_growth","income","inherit","business","sharing") else 1


def value_error(key,value):
    spec = CATALOG[key]
    scale = factor(key)
    if value!=int(value) or not spec.minimum<=value<=spec.maximum:
        return f"Допустимый диапазон {spec.minimum/scale:g}–{spec.maximum/scale:g} {spec.unit}. Проверьте точность числа."
    if value==spec.base:
        return "Значение совпадает с исходным правилом."
    if key=="wage" and value<BASE.wage:
        return "Для понижения базового минимума требуется отдельная модель изменения конституционной нормы."


def description(key,grouped=False):
    spec = CATALOG[key]
    if key=="cap" and grouped:
        return dict(label="Лимит жилья на группу компаний",mechanism=(
            "Суммировать владение всеми компаниями одной контролирующей семьи. "
            "Проверять общую вместимость при покупке. После срока взыскать до $1 200 за лишний "
            "объект в год с компаний группы. Для неизвестных собственников считать отдельно."))
    return dict(label=spec.label,mechanism=spec.mechanism)


def referendum(rules):
    return rules.get("income",0)>BASE.income or rules.get("inherit",0)>0 or rules.get("business",0)>BASE.business


def recognize(string):
    s = re.sub(r"\s+", " ", string.strip(" .!?")).strip()
    s = re.sub(r"^(?:(?:в пределах|на территории) штата|в штате колорадо|statewide) ", "", s)
    s = re.sub(r" (?:(?:в пределах|на территории|по всему) штата?(?: колорадо)?|в штате(?: колорадо)?|по всему штату|в колорадо|statewide|in colorado|(?:within|in|across) the state(?: of colorado)?)$", "", s)
    numbers = re.findall(r"\d+(?:\.\d+)?", s)
    for condition, reason in GAPS:
        if re.search(condition, s):
            return None, reason
    if len(numbers) != 1 or "#" in s:
        if not numbers and not any(re.search(pat,s) for pat,_ in TOPICS):
            return None, "Для этого действия нет исполняемого механизма. Оценка поддержки и последствий недоступна."
        return None, "Укажите одно абсолютное значение и единицу измерения для каждой нормы."
    if re.search(r"\.\d{3,}",numbers[0]):
        return None, "Неоднозначная запись числа. Укажите целое без разделителя тысяч или до двух десятичных знаков."
    pattern = s.replace(numbers[0], "#")
    for key, shapes in PATTERNS.items():
        if not any(re.fullmatch(r, pattern) for r in shapes):
            continue
        spec = CATALOG[key]
        value = Decimal(numbers[0])*factor(key)
        if error:=value_error(key,value):
            return None,error
        if ((s.startswith(("повысить", "raise")) and spec.base is not None and value < spec.base)
                or (s.startswith(("снизить", "lower")) and spec.base is not None and value > spec.base)):
            return None, "Направление изменения противоречит исходной ставке."
        return key, int(value)
    return None, "Не хватает правила для указанного действия, области действия или условий. Сверьте формулировку с примерами."


@lru_cache(maxsize=256)
def reference(ref, stamp):
    with closing(connect()) as db:
        row = db.execute("SELECT rowid,book,caption FROM pages WHERE pages MATCH ? AND citation=? ORDER BY rowid LIMIT 1",
                         ('citation:"'+ref.replace('"','""')+'"',ref)).fetchone()
        if row:
            url = db.execute("SELECT url FROM books WHERE book=?",(row["book"],)).fetchone()[0]
            return dict(ref=ref, title=row["caption"], id=row["rowid"], url=url)


def sources(keys, ballot, text, unknown, monthly):
    refs = dict(pair for k in keys for pair in CATALOG[k].sources)
    refs.update({"Art. V §21":"Проверить единство предмета", "Art. V §22":"Прохождение обеих палат",
                 "Art. IV §11":"Подпись и вето"})
    if ballot:
        refs["Art. X §20"] = "Проверка необходимости голосования избирателей по налогам"
    for k in monthly:
        if RULES[k].citation:
            refs.setdefault(RULES[k].citation,"Близкий инструмент помесячной модели · "+RULES[k].label)
    with closing(connect()) as db:
        if unknown:
            # Search only literal words in the archived headings, always label as suggestions.
            terms = [v for k, v in LOOKUP.items() if k in text]
            terms += [s for s in re.findall("[a-z]{5,}",text) if s not in {
                "should","would","colorado","state","prohibit","increase","reduce","every","allow","require","companies"}]
            for term in dict.fromkeys(terms[:4]):
                hits = db.execute("SELECT citation FROM pages WHERE pages MATCH ? AND citation!='' ORDER BY rank LIMIT 2",
                                  ('caption:"'+term+'"',))
                for hit in hits:
                    refs.setdefault(hit[0], "Поиск по заголовкам, проверить вручную · "+term)
    from ..state.library import INDEX
    stamp = INDEX.stat().st_mtime_ns
    return [dict(row,reason=reason) for ref,reason in refs.items() if (row:=reference(ref,stamp))]


def analyze(text):
    if not isinstance(text,str) or not 1 <= len(text.strip()) <= 2000:
        raise ValueError("Введите от 1 до 2 000 символов.")
    clean = re.sub(r"(?<=\d),(?=\d)",".",text.casefold().replace("ё","е"))
    # A proposal may explicitly opt into a package. Unknown clauses still
    # block the entire package. Dates refer to implementation, not the vote.
    package = clean.strip().startswith(("пакет:", "package:"))
    clean = re.sub(r"^\s*(пакет|package):\s*", "", clean)
    schedule = re.match(r"^\s*(?:с|from) (\d{4})(?: года)?(?: (?:по|through) (\d{4})(?: год)?)?[, ]+(.+)$",clean,re.S)
    start, end = 2027, None
    if schedule:
        start, end = int(schedule[1]), int(schedule[2]) if schedule[2] else None
        clean = schedule[3]
    clauses = [s.strip(" .") for s in re.split(r"[\n;,]|\.\s+|\s+(?:and|и(?!\s+закупок\b)|а также)\s+",clean) if s.strip(" .")]
    rules, gaps, related = {}, [], []
    if not 2027<=start<=2076 or (end is not None and not start<=end<=2076):
        gaps.append(dict(clause=text, reason="Проверьте начало и конец действия в диапазоне 2027–2076."))
    modifiers = {}
    for clause in clauses or [clean]:
        qualifier = re.fullmatch(r"(.+?) (?:при доходе семьи ниже|кроме семей с доходом от|if household income is below) \$?(\d+) (?:в месяц|per month)",clause)
        phase = re.fullmatch(r"(.+?) (?:за|over) (\d+) (?:лет|года?|years?)",clause)
        core = (qualifier or phase)[1] if qualifier or phase else clause
        group = re.fullmatch(r"(.+?) (?:с учетом общего контроля|under common control)",core)
        relief = RENT_AID.fullmatch(core)
        if relief:
            share,value = int(relief[1]),int(relief[2])
            error = value_error("rent_aid",value)
            if share>100:
                key,value = None,"Доля дохода семьи должна быть от 0 до 100%."
            elif error:
                key,value = None,error
            else:
                key = "rent_aid"
                modifiers["rent_aid_target"] = {"burden":share}
                if relief[3]:
                    modifiers["rent_aid_target"]["applications"] = APPLICATIONS.copy()
        else:
            key, value = recognize(group[1] if group else core)
        if group:
            if key!="cap":
                key, value = None, "Общий контроль применяется к лимиту жилья на компании."
            else:
                modifiers["consolidated"] = True
        if qualifier:
            limit = int(qualifier[2])
            if key not in ("child","senior","dividend","rent_aid") or not 1<=limit<=1000000:
                key, value = None, "Месячный порог применяется к выплатам и должен быть от $1 до $1 000 000."
            else:
                modifiers[key+"_below"] = limit
        if phase:
            if key!="cap" or not 1<=int(phase[2])<=25:
                key, value = None, "Срок продажи от 1 до 25 лет применяется к лимиту собственности."
            else:
                modifiers["phase"] = int(phase[2])
        if not key or key in rules:
            related.extend(k for pattern,k in TOPICS if re.search(pattern,clause))
            gaps.append(dict(clause=clause, reason=value if not key else "Два значения одного правила. Оставьте одно."))
        else:
            rules[key] = value
    if not package and len({CATALOG[k].domain for k in rules}) > 1:
        gaps.append(dict(clause=text, reason="Разные предметы регулирования. Для общего голосования начните текст со слова «Пакет» и двоеточия."))
    ballot = referendum(rules)
    keys = list(dict.fromkeys([*rules,*related]))
    monthly = [k for k,pattern in MONTHLY.items() if k not in CATALOG and len(clean)<=400 and
               any(re.search(pattern,g["clause"]) for g in gaps)]
    other = []
    if gaps:
        for pattern, participants in (
            (r"школ|образовани|school|education",["Ученики","Родители","Учителя","Школы"]),
            (r"здравоохран|медицин|health care|hospital",["Пациенты","Больницы","Страховщики"]),
            (r"выброс|эколог|pollution|emission",["Промышленность","Местные жители","Надзорные органы"]),
            (r"предприяти|компани|корпорац|бизнес|compan|corporat",["Компании","Сотрудники"]),
            (r"ипотек|mortgage",["Заёмщики","Банки"]),
            (r"муниципал|municipal",["Муниципалитеты"])):
            if re.search(pattern,clean):
                other.extend(participants)
    terms = [dict(key=k,value=v,unit=CATALOG[k].unit,**description(k,modifiers.get("consolidated")),
                  base=CATALOG[k].base) for k,v in rules.items()]
    return dict(text=text, ready=bool(rules) and not gaps, rules={**rules,**modifiers} if not gaps else {}, terms=terms,
                package=package, start=start,end=end,modifiers=modifiers,
                groups=list(dict.fromkeys([g for k in keys for g in CATALOG[k].groups]+other)),
                monthly=[RULES[k].label for k in monthly],
                needs=[CATALOG[k].label for k in dict.fromkeys(related) if k not in rules],
                gaps=gaps, ballot=ballot, sources=sources(keys,ballot,clean,bool(gaps),monthly), archive=LANDING)
