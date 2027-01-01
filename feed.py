"""FEED: 38 भारतीय हिंदी news sites, गलत शब्दों का filter, खबर छाँटना।
अकेले चलाओ (python feed.py) तो बताएगा कौन सी site चालू है।
"""
import html
import re
import unicodedata
import urllib.parse
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime

MAX_AGE_HOURS = 24      # इससे पुरानी खबर नहीं

# ===================== SITES =====================
SITES = [
    ("अमर उजाला", "amarujala.com", "https://www.amarujala.com/rss/breaking-news.xml"),
    ("दैनिक जागरण", "jagran.com", "https://rss.jagran.com/rss/news/national.xml"),
    ("दैनिक भास्कर", "bhaskar.com", "https://www.bhaskar.com/rss-v1--category-1061.xml"),
    ("NDTV इंडिया", "ndtv.in", "https://feeds.feedburner.com/ndtvkhabar-latest"),
    ("ABP लाइव", "abplive.com", "https://www.abplive.com/news/india/feed"),
    ("TV9 भारतवर्ष", "tv9hindi.com", "https://www.tv9hindi.com/feed"),
    ("आज तक", "aajtak.in", None),
    ("न्यूज़18 हिंदी", "hindi.news18.com", None),
    ("ज़ी न्यूज़ हिंदी", "zeenews.india.com/hindi", None),
    ("लाइव हिन्दुस्तान", "livehindustan.com", None),
    ("नवभारत टाइम्स", "navbharattimes.indiatimes.com", None),
    ("जनसत्ता", "jansatta.com", "https://www.jansatta.com/feed/"),
    ("पत्रिका", "patrika.com", None),
    ("प्रभात खबर", "prabhatkhabar.com", "https://www.prabhatkhabar.com/feed"),
    ("वनइंडिया हिंदी", "hindi.oneindia.com", None),
    ("इंडिया टीवी", "indiatv.in", None),
    ("न्यूज़24", "news24online.com", None),
    ("पंजाब केसरी", "punjabkesari.in", None),
    ("नईदुनिया", "naidunia.com", None),
    ("हरिभूमि", "haribhoomi.com", None),
    ("मनीकंट्रोल हिंदी", "hindi.moneycontrol.com", None),
    ("इकनॉमिक टाइम्स हिंदी", "hindi.economictimes.com", None),
    ("नवभारत", "navbharatlive.com", None),
    ("लल्लूराम", "lalluram.com", None),
    ("न्यूज़ट्रैक", "newstrack.com", None),
    ("एशियानेट हिंदी", "hindi.asianetnews.com", None),
    ("गैजेट्स360 हिंदी", "gadgets360.com/hindi", None),
    ("लल्लनटॉप", "thelallantop.com", None),
    ("देशबन्धु", "deshbandhu.co.in", None),
    ("IBC24", "ibc24.in", None),
    ("ETV भारत", "etvbharat.com/hi", None),
    ("टाइम्स नाउ नवभारत", "timesnowhindi.com", None),
    ("वेबदुनिया", "hindi.webdunia.com", None),
    ("दैनिक ट्रिब्यून", "dainiktribuneonline.com", None),
    ("स्वदेश", "swadeshnews.in", None),
    ("क्विंट हिंदी", "hindi.thequint.com", None),
    ("कृषि जागरण", "hindi.krishijagran.com", None),
    ("क्रिकट्रैकर हिंदी", "crictracker.com/hindi", None),
]

# ===================== गलत शब्दों का FILTER =====================
# शब्द के अंदर कहीं भी मिले तो block
ANYWHERE = """
हत्या हत्यारा आत्महत्या खुदकुशी ख़ुदकुशी फांसी फाँसी मर्डर सुसाइड कत्ल क़त्ल मौत मृत्यु मृतक
बलात्कार दुष्कर्म गैंगरेप यौन छेड़छाड़ अश्लील पोर्न सेक्स नग्न अपहरण किडनैप
गोलीबारी गोलीकांड एनकाउंटर आतंक धमाका विस्फोट नरसंहार लिंचिंग दंगा दंगे सांप्रदायिक
अपराध आरोपी गिरफ्तार गिरफ़्तार हमला हमलावर लूटपाट डकैती तस्करी हिंसा
दुर्घटना हादसा एक्सीडेंट घायल जख्मी ज़ख्मी लाश तलवार पिस्तौल तमंचा
ड्रग्स गांजा चरस अफीम हेरोइन कोकीन शराब सट्टा जुआ कैसीनो लॉटरी
suicide murder rape porn terror
""".split()

# पूरा शब्द मिले तभी block (वरना "केशव", "रेपो रेट" जैसे शब्द फँस जाते)
WHOLE = """
मरा मरे मरी मारा मारे मारी मारपीट शव खून ख़ून रेप गोली चाकू बम बंदूक जहर ज़हर आग जलकर डूबा डूबे डूबने डूबकर
पीटा पीटकर पिटाई चोरी ठगी पुलिस जेल कोर्ट FIR धर्मांतरण जिहाद युद्ध मिसाइल
kill killed killing dead death blood gun bomb weapon drug drugs sex nude kidnap crime
police jail attack violence accident injured corpse fire war
""".split()

SPLIT = re.compile(r"[\s।॥,.!?:;\"'()\[\]{}\-–—|/\\…#‘’“”&+*=<>_]+")


def norm(text):
    text = unicodedata.normalize("NFD", text or "").replace("\u093c", "")  # नुक्ता हटाओ
    text = text.replace("\u200c", "").replace("\u200d", "").replace("\u0901", "\u0902")
    return unicodedata.normalize("NFC", text).lower()


def tokens(text):
    return [t for t in SPLIT.split(norm(text)) if t]


_ANY = [norm(w) for w in ANYWHERE]
_WHOLE = {norm(w) for w in WHOLE}


def blocked(text):
    """पहला रोका गया शब्द लौटाता है, वरना None।"""
    for t in tokens(text):
        if t in _WHOLE:
            return t
        for bad in _ANY:
            if bad in t:
                return bad
    return None


# ===================== खबर पढ़ना =====================
import xml.etree.ElementTree as ET


UA = {"User-Agent": "Mozilla/5.0 (compatible; PravahNewsBot/1.0)"}


def google_news_url(domain):
    q = urllib.parse.quote(f"site:{domain} when:1d")
    return f"https://news.google.com/rss/search?q={q}&hl=hi&gl=IN&ceid=IN:hi"


def clean(text):
    text = re.sub(r"<[^>]+>", " ", html.unescape(text or ""))
    text = re.sub(r"https?://\S+|www\.\S+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def parse_date(text):
    text = (text or "").strip()
    if not text:
        return None
    try:
        d = parsedate_to_datetime(text)
    except (ValueError, TypeError):
        try:
            d = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:  # भारतीय sites अक्सर timezone नहीं लिखतीं
        d = d.replace(tzinfo=timezone(timedelta(hours=5, minutes=30)))
    return d


def parse_feed(content, site, from_google=False):
    content = re.sub(rb"[\x00-\x08\x0b\x0c\x0e-\x1f]", b"", content).lstrip()
    if b"<!ENTITY" in content:
        return []
    root = ET.fromstring(content)
    out = []
    for node in root.iter():
        if node.tag.split("}")[-1] not in ("item", "entry"):
            continue
        f = {}
        for child in node:
            f.setdefault(child.tag.split("}")[-1], "".join(child.itertext()))
        title = clean(f.get("title"))
        summary = clean(f.get("description") or f.get("summary"))[:500]
        if from_google:
            title = re.sub(r"\s+[-–|]\s+[^-–|]{2,40}$", "", title)
            summary = ""  # Google News में सिर्फ़ headline होती है
        when = parse_date(f.get("pubDate") or f.get("published") or f.get("updated") or f.get("date"))
        # हिंदी वाली खबर ही चाहिए
        if title and when and re.search(r"[\u0900-\u097F]", title):
            out.append({"title": title, "summary": summary, "time": when, "site": site})
    return out


def fetch_site(site):
    import requests
    name, domain, rss = site
    for url, google in ((rss, False), (google_news_url(domain), True)):
        if not url:
            continue
        try:
            r = requests.get(url, headers=UA, timeout=20)
            r.raise_for_status()
            items = parse_feed(r.content, name, google)
            cutoff = datetime.now(timezone.utc) - timedelta(hours=MAX_AGE_HOURS)
            items = [i for i in items if i["time"] >= cutoff]
            if items:
                return items[:15], ("google" if google else "rss")
        except Exception:  # एक site खराब हो तो बाकी चलती रहें
            continue
    return [], "fail"


def fetch_all():
    with ThreadPoolExecutor(10) as pool:
        results = list(pool.map(fetch_site, SITES))
    report = {s[0]: (len(items), how) for s, (items, how) in zip(SITES, results)}
    return [i for items, _ in results for i in items], report


def words(title):
    return {w for w in tokens(title) if len(w) > 2}


def similar(a, b):
    if not a or not b:
        return False
    return len(a & b) / min(len(a), len(b)) >= 0.5


def candidates(items, history_titles, limit=60):
    """unsafe और पहले डाली खबरें हटाओ; जो खबर ज़्यादा sites पर है वो ऊपर।"""
    old = [words(t) for t in history_titles]
    groups = []
    for it in sorted(items, key=lambda x: x["time"], reverse=True):
        if blocked(it["title"] + " " + it["summary"]):
            continue
        w = words(it["title"])
        if any(similar(w, o) for o in old):
            continue
        for g in groups:
            if similar(w, g["words"]):
                g["sites"].add(it["site"])
                g["titles"].append(it["title"])
                if len(it["summary"]) > len(g["summary"]):
                    g["summary"] = it["summary"]
                break
        else:
            groups.append({"words": w, "sites": {it["site"]}, "titles": [it["title"]],
                           "summary": it["summary"], "time": it["time"]})
    # बिना जानकारी वाली, सिर्फ़ एक site की खबर से caption नहीं बनाना
    groups = [g for g in groups if len(g["summary"]) >= 80 or len(g["sites"]) >= 2]
    groups.sort(key=lambda g: (len(g["sites"]), g["time"]), reverse=True)
    picked, per_site = [], {}
    for g in groups:
        first = sorted(g["sites"])[0]
        if len(g["sites"]) == 1:
            if per_site.get(first, 0) >= 4:
                continue
            per_site[first] = per_site.get(first, 0) + 1
        picked.append(g)
        if len(picked) >= limit:
            break
    return picked


if __name__ == "__main__":
    items, report = fetch_all()
    for name, (count, how) in report.items():
        print(f"{'OK ' if count else 'XX '} {name}: {count} ({how})")
    print(f"\n{sum(n > 0 for n, _ in report.values())}/{len(report)} sites चालू, कुल {len(items)} खबरें")
