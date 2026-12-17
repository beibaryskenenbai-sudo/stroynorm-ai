"""Educational index of Kazakhstan construction documents. Metadata, not full text."""
from dataclasses import dataclass, asdict
from html.parser import HTMLParser
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
import re
import unicodedata

CONSTRUCTION = "https://new-shop.ksm.kz/egfntd/ntdgo/kds/"
STANDARDS = "https://new-shop.ksm.kz/catalog/"
AGSK = "https://kazniisa.kz/centres/center-for-regulation-in-construction"
PRICING = "https://www.gov.kz/org/aqmola/documents/details/962763?lang=ru"
CHECKED = "17.12.2026"
CATEGORIES = ("СН РК", "СП РК", "СНиП", "ГОСТ / СТ РК", "Сметные нормативы", "Другие документы")
TOPICS = ("Бетон", "Арматура", "Кирпичная кладка", "Кладка из газоблоков", "Опалубка", "Штукатурка", "Покраска", "Стяжка пола", "Керамическая плитка", "Гипсокартон", "Ламинат", "Земляные работы", "Песчано-щебёночная подготовка", "Утепление", "Кровля", "Балка и прогиб", "ВОР и смета")
STRUCT = TOPICS[:5] + ("Балка и прогиб",)
FINISH = TOPICS[5:11]
GROUND = TOPICS[11:13]
EST = ("ВОР и смета",)

@dataclass(frozen=True)
class Document:
    code: str
    title: str
    category: str
    url: str
    topics: tuple
    source: str = "КазСтандарт · строительный перечень"
    note: str = "Шифр есть в перечне; редакцию и статус необходимо сверить."

def pair(code, sp, title, topics):
    return (Document("СН РК "+code,title,"СН РК",CONSTRUCTION,topics),
            Document("СП РК "+sp,title,"СП РК",CONSTRUCTION,topics))

def gost(code, title, ident, topics):
    return Document("ГОСТ "+code,title,"ГОСТ / СТ РК",f"https://new-shop.ksm.kz/catalog/document/{ident}/",topics,
                    "КазСтандарт · карточка стандарта","Проверьте действующий статус и изменения в карточке.")

def price(code,title,url=PRICING):
    return Document(code,title,"Сметные нормативы",url,EST,"Официальный источник РК","Проверьте год, регион, редакцию и применимость по АГСК-5.")

DOCS = (
    *pair("5.03-07-2013","5.03-107-2013","Несущие и ограждающие конструкции",STRUCT),
    *pair("5.01-01-2013","5.01-101-2013","Земляные сооружения, основания и фундаменты",GROUND+("Бетон",)),
    *pair("5.01-02-2013","5.01-102-2013","Основания зданий и сооружений",GROUND),
    *pair("2.04-05-2014","2.04-108-2014","Изоляционные и отделочные покрытия",FINISH+("Утепление","Кровля")),
    *pair("2.04-07-2022","2.04-107-2022","Тепловая защита зданий",("Утепление",)),
    *pair("3.02-36-2012","3.02-136-2012","Полы",("Стяжка пола","Керамическая плитка","Ламинат")),
    *pair("3.02-37-2013","3.02-137-2013","Крыши и кровли",("Кровля",)),
    Document("СП РК 5.06-11-2004","Ограждающие конструкции с применением гипсокартонных листов","СП РК",CONSTRUCTION,("Гипсокартон",)),
    Document("СП РК 1.01-104-2014","Строительная терминология: конструкции и материалы","СП РК",CONSTRUCTION,()),
    Document("СП РК 2.03-30-2017","Строительство в сейсмических районах","СП РК",CONSTRUCTION,("Балка и прогиб",)),
    Document("СП РК 2.03-31-2020","Застройка территории города Алматы с учетом сейсмического микрозонирования","СП РК",CONSTRUCTION,()),
    Document("НТП РК 01-01-3.1(4.1)-2012","Снеговые и ветровые нагрузки","Другие документы",CONSTRUCTION,("Балка и прогиб","Кровля")),
    Document("НТП РК 01-01-5.1-2013","Температурные воздействия","Другие документы",CONSTRUCTION,("Балка и прогиб",)),
    Document("СНиП РК 2.03-01-2001","Геофизика опасных природных воздействий","СНиП",CONSTRUCTION,(),note="Историческое обозначение в перечне; статус и замену обязательно сверить."),
    Document("СНиП РК 3.01-02Ас-2016","Нормы и правила проектирования комплексного благоустройства на территории города Астаны","СНиП",CONSTRUCTION,(),note="Обозначение в перечне; статус, территорию и редакцию сверить."),
    Document("СНиП РК 4.01-02-2009","Водоснабжение. Наружные сети и сооружения","СНиП",CONSTRUCTION,(),note="Историческое обозначение в перечне; статус и замену обязательно сверить."),
    Document("СНиП 1.05.03-87","Нормы задела в жилищном строительстве с учетом комплексной застройки","СНиП",CONSTRUCTION,(),note="Историческое обозначение; не считать действующим без проверки."),
    gost("26633-2015","Бетоны тяжелые и мелкозернистые. Технические условия",63779,("Бетон","Стяжка пола")),
    gost("34028-2016","Прокат арматурный для железобетонных конструкций. Технические условия",67570,("Арматура",)),
    gost("530-2012","Кирпич и камень керамические. Общие технические условия",38135,("Кирпичная кладка",)),
    gost("31360-2024","Изделия для каменной кладки. Блоки из ячеистого бетона автоклавного твердения. Технические условия",75674,("Кладка из газоблоков",)),
    gost("13996-2019","Плитки керамические. Общие технические условия",73955,("Керамическая плитка",)),
    gost("27180-2019","Плитки керамические. Методы испытаний",73804,("Керамическая плитка",)),
    gost("32614-2012","Плиты гипсовые строительные. Технические условия",58895,("Гипсокартон",)),
    gost("31357-2007","Смеси сухие строительные на цементном вяжущем. Общие технические условия",38156,("Штукатурка","Стяжка пола","Керамическая плитка")),
    gost("8736-2014","Песок для строительных работ. Технические условия",59565,("Песчано-щебёночная подготовка","Бетон")),
    gost("32304-2013","Ламинированные напольные покрытия",56174,("Ламинат",)),
    gost("32314-2023","Изделия из минеральной ваты теплоизоляционные промышленного производства, применяемые в строительстве",75295,("Утепление",)),
    gost("23732-2011","Вода для бетонов и строительных растворов. Технические условия",48634,("Бетон","Кирпичная кладка","Штукатурка")),
    price("НДЦС РК 8.01-08-2022","Порядок определения сметной стоимости строительства"),
    price("СЦЗТ РК 8.04-13-2025","Сметные цены на затраты труда"),
    price("ССЦ РК 8.04-08-2025","Сметные цены на строительные материалы"),
    price("НДЦС РК 8.04-03-2025","Единичные сметные цены"),
    price("СЦЭМ РК 8.04-11-2025","Сметные цены на эксплуатацию строительных машин и механизмов"),
    price("НДЦС РК 8.01-10-2026","Методические документы по разработке сметных норм",CONSTRUCTION),
)

def normalize(value):
    return re.sub(r"\s+","",unicodedata.normalize("NFKC",str(value)).casefold().replace("ё","е").translate(str.maketrans("–—−","---")))

def search_docs(query="", category=None, topic=None, docs=DOCS):
    words = [normalize(w) for w in query.split() if normalize(w)]
    return [d for d in docs if (not category or d.category==category)
            and (not topic or topic in d.topics)
            and all(w in normalize(d.code+" "+d.title+" "+d.category+" "+" ".join(d.topics)) for w in words)]

def context_docs(topic):
    return search_docs(topic=topic)

def reference_rows(topics):
    selected = {t.replace(" (упаковки)","") for t in topics}
    return [{"Шифр":d.code,"Название":d.title,"Источник":d.url,"Примечание":d.note}
            for d in DOCS if selected.intersection(d.topics)]

def infer_category(code):
    s = code.upper().strip()
    if s.startswith("СНИП"): return "СНиП"
    if s.startswith("СН РК"): return "СН РК"
    if s.startswith("СП РК"): return "СП РК"
    if s.startswith(("ГОСТ","СТ РК")): return "ГОСТ / СТ РК"
    if s.startswith(("НДЦС","СЦЗТ","ССЦ","СЦЭМ","ЭСН","ЕРС","СНБ","СЦП","СНЦ","СЦС","СЦО","СЦИ")): return "Сметные нормативы"
    return "Другие документы"

class _Rows(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows=[]; self.row=None; self.cell=None; self.url=None
    def handle_starttag(self, tag, attrs):
        if tag=="tr": self.row=[]
        elif tag in ("td","th") and self.row is not None: self.cell=[]; self.url=None
        elif tag=="a" and self.cell is not None and not self.url: self.url=dict(attrs).get("href")
    def handle_data(self,data):
        if self.cell is not None: self.cell.append(data)
    def handle_endtag(self,tag):
        if tag in ("td","th") and self.cell is not None and self.row is not None:
            self.row.append((" ".join("".join(self.cell).split()),self.url)); self.cell=None
        elif tag=="tr" and self.row is not None:
            self.rows.append(self.row); self.row=None; self.cell=None

# Codes in the public committee table; titles are metadata only.
_CODE = re.compile(r"^(?:СНиП|СН\s+РК|СП\s+РК|ГОСТ|СТ\s+РК|НТП\s+РК|РДС|НДЦС|СЦЗТ|ССЦ|СЦЭМ|ЭСН|ЕРС|СНБ|СЦП|СНЦ|СЦС|СЦО|СЦИ|АГСК|МСП|МСН|НП|НТД|РК)\s*[^\n]*\d",re.I)

def parse_catalog(html):
    parser=_Rows(); parser.feed(html)
    result={}
    for row in parser.rows:
        for i,(code,link) in enumerate(row[:-1]):
            title,tlink=row[i+1]
            if not _CODE.match(code) or not title or len(code)>100 or len(title)>600: continue
            # Never expose external URLs supplied by the downloaded HTML.
            url=urljoin(CONSTRUCTION, link or tlink or CONSTRUCTION)
            parsed=urlparse(url)
            if parsed.scheme!="https" or parsed.netloc!="new-shop.ksm.kz": url=CONSTRUCTION
            d=Document(code,title,infer_category(code),url,(),note="Загружено из публичного перечня. Статус, редакцию и применимость сверить.")
            result.setdefault(normalize(code),d)
            break
    return list(result.values())

def fetch_catalog():
    req=Request(CONSTRUCTION,headers={"User-Agent":"StroyNorm-Edu/9.0 (public document metadata)"})
    with urlopen(req,timeout=12) as response:
        if urlparse(response.geturl()).netloc!="new-shop.ksm.kz": raise ValueError("Неожиданный адрес источника.")
        raw=response.read(8*1024*1024+1)
        if len(raw)>8*1024*1024: raise ValueError("Перечень слишком большой.")
        encoding=response.headers.get_content_charset() or "utf-8"
    docs=parse_catalog(raw.decode(encoding,errors="replace"))
    if not docs: raise ValueError("Не удалось распознать таблицу перечня.")
    return docs

def merge_catalog(extra):
    result={normalize(d.code):d for d in DOCS}
    for d in extra: result.setdefault(normalize(d.code),d)
    return tuple(result.values())
