#!/usr/bin/env python3
"""Static, crawlable pages for search engines: a landing page per language, a page per city and language, sitemap.xml.

The app itself is a JS map: a crawler sees almost no text. These pages state, from data/shops.json, which kinds of
places exist in a city and how many have known opening hours, and send people into the app at that city.
Nothing here claims a place is open now: the live answer is the app's job.

    python3 tools/seo.py [--out DIR]      (default: the repository root; run by the deploy workflow)
"""
import argparse
import html
import json
import pathlib
import statistics
import sys
from collections import defaultdict

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "https://betahopen.app"
LANGS = ("he", "ru", "en")
ISRAEL = (29.4, 33.4, 34.2, 35.9)  # lat min/max, lon min/max; the data also holds Jordan and the West Bank

# key = the Hebrew city name as written in addr:city after normalise(); (slug, ru, en)
TEL_AVIV = "תל אביב-יפו"
CITIES = {
    TEL_AVIV: ("tel-aviv", "Тель-Авив", "Tel Aviv-Yafo"),
    "ירושלים": ("jerusalem", "Иерусалим", "Jerusalem"),
    "חיפה": ("haifa", "Хайфа", "Haifa"),
    "ראשון לציון": ("rishon-lezion", "Ришон-ле-Цион", "Rishon LeZion"),
    "נתניה": ("netanya", "Нетания", "Netanya"),
    "באר שבע": ("beer-sheva", "Беэр-Шева", "Beer Sheva"),
    "פתח תקווה": ("petah-tikva", "Петах-Тиква", "Petah Tikva"),
    "רמת גן": ("ramat-gan", "Рамат-Ган", "Ramat Gan"),
    "אשדוד": ("ashdod", "Ашдод", "Ashdod"),
    "חולון": ("holon", "Холон", "Holon"),
    "אשקלון": ("ashkelon", "Ашкелон", "Ashkelon"),
    "הרצליה": ("herzliya", "Герцлия", "Herzliya"),
    "אילת": ("eilat", "Эйлат", "Eilat"),
    "כפר סבא": ("kfar-saba", "Кфар-Саба", "Kfar Saba"),
    "רחובות": ("rehovot", "Реховот", "Rehovot"),
    "בת ים": ("bat-yam", "Бат-Ям", "Bat Yam"),
    "חדרה": ("hadera", "Хадера", "Hadera"),
    "כרמיאל": ("karmiel", "Кармиэль", "Karmiel"),
    "רעננה": ("raanana", "Раанана", "Raanana"),
    "עפולה": ("afula", "Афула", "Afula"),
    "נהריה": ("nahariya", "Нагария", "Nahariya"),
    "הוד השרון": ("hod-hasharon", "Ход-ха-Шарон", "Hod HaSharon"),
    "נצרת": ("nazareth", "Назарет", "Nazareth"),
    "טבריה": ("tiberias", "Тверия", "Tiberias"),
    "רמת השרון": ("ramat-hasharon", "Рамат-ха-Шарон", "Ramat HaSharon"),
    "גבעתיים": ("givatayim", "Гиватаим", "Givatayim"),
    "בני ברק": ("bnei-brak", "Бней-Брак", "Bnei Brak"),
    "רמלה": ("ramla", "Рамла", "Ramla"),
    "מודיעין-מכבים-רעות": ("modiin", "Модиин", "Modi'in-Maccabim-Re'ut"),
    "עכו": ("akko", "Акко", "Akko"),
    "קרית ביאליק": ("kiryat-bialik", "Кирьят-Бялик", "Kiryat Bialik"),
    "בית שמש": ("beit-shemesh", "Бейт-Шемеш", "Beit Shemesh"),
    "קרית גת": ("kiryat-gat", "Кирьят-Гат", "Kiryat Gat"),
    "ראש העין": ("rosh-haayin", "Рош-ха-Аин", "Rosh HaAyin"),
    "נס ציונה": ("ness-ziona", "Нес-Циона", "Ness Ziona"),
    "אור יהודה": ("or-yehuda", "Ор-Иегуда", "Or Yehuda"),
    "נתיבות": ("netivot", "Нетивот", "Netivot"),
    "יבנה": ("yavne", "Явне", "Yavne"),
    "קרית שמונה": ("kiryat-shmona", "Кирьят-Шмона", "Kiryat Shmona"),
    "קרית אתא": ("kiryat-ata", "Кирьят-Ата", "Kiryat Ata"),
    "נוף הגליל": ("nof-hagalil", "Нофит (Нацерет-Илит)", "Nof HaGalil"),
    "קרית מוצקין": ("kiryat-motzkin", "Кирьят-Моцкин", "Kiryat Motzkin"),
    "גדרה": ("gedera", "Гедера", "Gedera"),
    "לוד": ("lod", "Лод", "Lod"),
    "קרית אונו": ("kiryat-ono", "Кирьят-Оно", "Kiryat Ono"),
    "שדרות": ("sderot", "Сдерот", "Sderot"),
    "זכרון יעקב": ("zikhron-yaakov", "Зихрон-Яаков", "Zikhron Ya'akov"),
    "צפת": ("safed", "Цфат", "Safed"),
    "דימונה": ("dimona", "Димона", "Dimona"),
    "קרית ים": ("kiryat-yam", "Кирьят-Ям", "Kiryat Yam"),
    "ערד": ("arad", "Арад", "Arad"),
    "כפר יונה": ("kfar-yona", "Кфар-Йона", "Kfar Yona"),
    "קדימה-צורן": ("kadima-zoran", "Кадима-Цоран", "Kadima-Zoran"),
    "בית שאן": ("beit-shean", "Бейт-Шеан", "Beit She'an"),
    "יקנעם עילית": ("yokneam", "Йокнеам-Илит", "Yokneam Illit"),
    "מגדל העמק": ("migdal-haemek", "Мигдаль-ха-Эмек", "Migdal HaEmek"),
    "אופקים": ("ofakim", "Офаким", "Ofakim"),
    "מבשרת ציון": ("mevaseret-zion", "Мевасерет-Цион", "Mevaseret Zion"),
    "יהוד-מונוסון": ("yehud", "Иегуд-Моносон", "Yehud-Monosson"),
    "באר יעקב": ("beer-yaakov", "Беэр-Яаков", "Be'er Ya'akov"),
    "קרית מלאכי": ("kiryat-malakhi", "Кирьят-Малахи", "Kiryat Malakhi"),
    "רמת ישי": ("ramat-yishai", "Рамат-Ишай", "Ramat Yishai"),
    "תל מונד": ("tel-mond", "Тель-Монд", "Tel Mond"),
    "גבעת שמואל": ("givat-shmuel", "Гиват-Шмуэль", "Givat Shmuel"),
}

# group -> (OSM tag values, label per language [singular noun phrase used in headings])
GROUPS = {
    "supermarket": ({"supermarket", "convenience", "greengrocer"},
                    {"he": "סופרמרקטים ומכולות", "ru": "Супермаркеты и магазины у дома", "en": "Supermarkets and groceries"}),
    "pharmacy": ({"pharmacy"}, {"he": "בתי מרקחת", "ru": "Аптеки", "en": "Pharmacies"}),
    "fuel": ({"fuel"}, {"he": "תחנות דלק", "ru": "АЗС", "en": "Petrol stations"}),
    "bakery": ({"bakery", "pastry"}, {"he": "מאפיות וקונדיטוריות", "ru": "Пекарни и кондитерские", "en": "Bakeries and pastry shops"}),
    "cafe": ({"cafe"}, {"he": "בתי קפה", "ru": "Кафе", "en": "Cafés"}),
    "restaurant": ({"restaurant", "fast_food", "ice_cream"},
                   {"he": "מסעדות ואוכל מהיר", "ru": "Рестораны и фастфуд", "en": "Restaurants and fast food"}),
}
PER_GROUP = 12  # named places listed per group on a city page

TEXT = {
    "he": {
        "brand": "בטוח? פתוח!",
        "home_title": "בטוח? פתוח! · מה פתוח עכשיו לידך, על מפה אחת",
        "home_desc": "מפה של כל החנויות, בתי המרקחת, המאפיות ותחנות הדלק בישראל, עם שעות פתיחה, כולל שבת וחגים. רואים מיד מה פתוח עכשיו לידך.",
        "home_h1": "מה פתוח עכשיו לידך?",
        "home_lead": "מפה אחת של חנויות, בתי מרקחת, מאפיות, תחנות דלק ומסעדות בישראל. כל מקום מסומן לפי מצבו: פתוח, נסגר בקרוב או סגור. כולל שבת וחגים.",
        "cities_h": "ערים",
        "city_title": "מה פתוח ב{city} · חנויות, בתי מרקחת ותחנות דלק | בטוח? פתוח!",
        "city_desc": "{n} מקומות ב{city} על המפה: סופרמרקטים, בתי מרקחת, תחנות דלק, מאפיות ובתי קפה. פותחים את המפה ורואים מה פתוח עכשיו.",
        "city_h1": "מה פתוח ב{city}",
        "city_lead": "במפה {n} מקומות ב{city}. בחרו קטגוריה או פתחו את המפה ורואים מה פתוח בדיוק עכשיו, כולל שבת וחגים.",
        "open_map": "פתיחת המפה ב{city}",
        "open_map_home": "פתיחת המפה",
        "count_h": "כמה מקומות יש לפי סוג",
        "col_kind": "סוג", "col_places": "מקומות",
        "list_h": "דוגמאות",
        "note": "הנתונים מ-OpenStreetMap, ממאגרים ציבוריים ומעדכוני הקהילה. שעות הפתיחה עלולות להשתנות. המפה מראה את המצב העדכני.",
        "other_langs": "שפות", "back": "כל הערים",
        "support": "תמיכה ביוצרים",
    },
    "ru": {
        "brand": "Точно открыто",
        "home_title": "Точно открыто: что открыто рядом сейчас, на одной карте Израиля",
        "home_desc": "Карта всех магазинов, аптек, пекарен и АЗС Израиля с часами работы, включая шаббат и праздники. Сразу видно, что открыто рядом прямо сейчас.",
        "home_h1": "Что открыто рядом прямо сейчас?",
        "home_lead": "Одна карта магазинов, аптек, пекарен, АЗС и ресторанов по всему Израилю. Каждое место помечено по состоянию: открыто, скоро закроется или закрыто. Шаббат и праздники учтены.",
        "cities_h": "Города",
        "city_title": "Что открыто в городе {city}: магазины, аптеки, АЗС | Точно открыто",
        "city_desc": "{city}: мест на карте — {n}. Супермаркеты, аптеки, АЗС, пекарни и кафе. Откройте карту и посмотрите, что открыто сейчас.",
        "city_h1": "Что открыто в городе {city}",
        "city_lead": "Мест на карте в городе {city}: {n}. Выберите категорию или откройте карту, чтобы увидеть, что открыто прямо сейчас, включая шаббат и праздники.",
        "open_map": "Открыть карту: {city}",
        "open_map_home": "Открыть карту",
        "count_h": "Сколько мест по типам",
        "col_kind": "Тип", "col_places": "Мест",
        "list_h": "Примеры",
        "note": "Данные: OpenStreetMap, открытые реестры и правки сообщества. Часы работы могут меняться. Актуальное состояние показывает карта.",
        "other_langs": "Языки", "back": "Все города",
        "support": "Поддержать создателей",
    },
    "en": {
        "brand": "Betcha it's open",
        "home_title": "Betcha it's open: what is open near you right now, on one map of Israel",
        "home_desc": "A map of every shop, pharmacy, bakery and petrol station in Israel with opening hours, Shabbat and holidays included. See at once what is open near you now.",
        "home_h1": "What is open near you right now?",
        "home_lead": "One map of shops, pharmacies, bakeries, petrol stations and restaurants across Israel. Every place is marked by its state: open, closing soon or closed. Shabbat and holidays are counted.",
        "cities_h": "Cities",
        "city_title": "What is open in {city}: shops, pharmacies, petrol stations | Betcha it's open",
        "city_desc": "{n} places in {city} on the map: supermarkets, pharmacies, petrol stations, bakeries and cafés. Open the map to see what is open now.",
        "city_h1": "What is open in {city}",
        "city_lead": "The map holds {n} places in {city}. Pick a category or open the map to see what is open right now, Shabbat and holidays included.",
        "open_map": "Open the map in {city}",
        "open_map_home": "Open the map",
        "count_h": "How many places by kind",
        "col_kind": "Kind", "col_places": "Places",
        "list_h": "Examples",
        "note": "Data: OpenStreetMap, open registries and community edits. Opening hours can change. The map shows the current state.",
        "other_langs": "Languages", "back": "All cities",
        "support": "Support the creators",
    },
}
HTML_LANG = {"he": ("he", "rtl"), "ru": ("ru", "ltr"), "en": ("en", "ltr")}
LOCALE = {"he": "he_IL", "ru": "ru_RU", "en": "en_US"}

CSS = """:root{color-scheme:light dark;--bg:#fff;--fg:#14202b;--mut:#5a6978;--card:#f3f6f9;--line:#d9e1e8;--acc:#0b7a4b}
@media(prefers-color-scheme:dark){:root{--bg:#0e141a;--fg:#e8eef3;--mut:#9fb0bf;--card:#16202a;--line:#263543;--acc:#3ecf8e}}
*{box-sizing:border-box}body{margin:0;font:16px/1.55 Rubik,system-ui,sans-serif;background:var(--bg);color:var(--fg)}
main{max-width:46rem;margin:0 auto;padding:1.25rem 1rem 3rem}a{color:var(--acc)}
h1{font-size:1.7rem;line-height:1.25;margin:.5rem 0}h2{font-size:1.2rem;margin:1.8rem 0 .6rem}
.lead{color:var(--mut)}.cta{display:inline-block;margin:1rem 0;padding:.8rem 1.2rem;border-radius:.8rem;background:var(--acc);color:#fff;font-weight:600;text-decoration:none}
table{width:100%;border-collapse:collapse}th,td{padding:.45rem .5rem;border-bottom:1px solid var(--line);text-align:start}
ul{padding-inline-start:1.2rem}li{margin:.2rem 0}.mut{color:var(--mut);font-size:.9rem}
.cities{display:flex;flex-wrap:wrap;gap:.4rem;padding:0;list-style:none}.cities a{display:block;padding:.3rem .7rem;border:1px solid var(--line);border-radius:2rem;background:var(--card);text-decoration:none}
nav.lang{display:flex;gap:.8rem}header{display:flex;justify-content:space-between;align-items:center;gap:1rem}
"""


def normalise(city):
    """addr:city is free text: 'תל אביב - יפו', 'תל אביב -יפו' and 'תל אביב' are one city."""
    c = "-".join(part.strip() for part in city.split("-"))
    return TEL_AVIV if c in ("תל אביב", TEL_AVIV) else c


def in_israel(lat, lon):
    return ISRAEL[0] < lat < ISRAEL[1] and ISRAEL[2] < lon < ISRAEL[3]


def group_of(tags):
    kind = tags.get("amenity") or tags.get("shop")
    for key, (values, _) in GROUPS.items():
        if kind in values:
            return key
    return None


def add_shop(acc, shop):
    """Count one shop into acc[city]; shops outside Israel, in unlisted cities or without a city are skipped."""
    _id, lat, lon, tags = shop
    city = tags.get("addr:city")
    if not city or not in_israel(lat, lon) or normalise(city) not in CITIES:
        return
    a = acc[normalise(city)]
    a["pts"].append((lat, lon))
    g = group_of(tags)
    if not g:
        return
    slot = a["groups"][g]
    slot["n"] += 1
    name = tags.get("name:he") or tags.get("name")
    if name:
        slot["rows"].append((name, tags.get("addr:street", "")))


def summarise(a):
    for s in a["groups"].values():
        s["rows"] = sorted(set(s["rows"]))[:PER_GROUP]
    return {"n": sum(s["n"] for s in a["groups"].values()),
            "lat": round(statistics.median(p[0] for p in a["pts"]), 4),
            "lon": round(statistics.median(p[1] for p in a["pts"]), 4),
            "groups": a["groups"]}


def collect(shops):
    """city key -> {'n', 'lat', 'lon', 'groups': {group: {'n', 'rows'}}}; only listed cities with 20+ places."""
    acc = defaultdict(lambda: {"pts": [], "groups": defaultdict(lambda: {"n": 0, "rows": []})})
    for shop in shops:
        add_shop(acc, shop)
    out = {city: summarise(a) for city, a in acc.items()}
    return {city: info for city, info in out.items() if info["n"] >= 20}


def prefix(lang):
    return "" if lang == "he" else f"{lang}/"


def city_url(lang, slug):
    return f"{SITE}/{prefix(lang)}c/{slug}/"


def home_url(lang):
    return f"{SITE}/" if lang == "he" else f"{SITE}/{lang}/"


def city_name(city, lang):
    _, ru, en = CITIES[city]
    return {"he": city, "ru": ru, "en": en}[lang]


def alternates(urls):
    tags = "".join(f'<link rel="alternate" hreflang="{lang}" href="{u}">\n' for lang, u in urls.items())
    return tags + f'<link rel="alternate" hreflang="x-default" href="{urls["he"]}">\n'


def node(kind, **fields):
    return {"@type": kind, **fields}


def jsonld(obj):
    doc = {"@context": "https://schema.org", **obj}
    return '<script type="application/ld+json">' + json.dumps(doc, ensure_ascii=False).replace("</", "<\\/") + "</script>"


def page(lang, title, desc, canonical, urls, body, ld):
    code, direction = HTML_LANG[lang]
    esc = html.escape
    return f"""<!doctype html>
<html lang="{code}" dir="{direction}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc, quote=True)}">
<link rel="canonical" href="{canonical}">
{alternates(urls)}<meta property="og:type" content="website">
<meta property="og:title" content="{esc(title, quote=True)}">
<meta property="og:description" content="{esc(desc, quote=True)}">
<meta property="og:url" content="{canonical}">
<meta property="og:locale" content="{LOCALE[lang]}">
<meta property="og:image" content="{SITE}/img/og.png?v=4">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="/img/icon.svg" type="image/svg+xml">
<style>{CSS}</style>
{jsonld(ld)}
</head>
<body>
<main>
{body}
</main>
</body>
</html>
"""


def lang_nav(urls, lang):
    t = TEXT[lang]
    labels = {"he": "עברית", "ru": "Русский", "en": "English"}
    links = " ".join(f'<a href="{u}" hreflang="{l}">{labels[l]}</a>' for l, u in urls.items() if l != lang)
    return f'<nav class="lang" aria-label="{t["other_langs"]}">{links}</nav>'


def app_link(lang, lat=None, lon=None):
    hashpart = f"#{lat},{lon},14" if lat is not None else ""
    return f"/?lang={lang}{hashpart}"


def render_home(lang, cities):
    t = TEXT[lang]
    esc = html.escape
    urls = {l: home_url(l) for l in LANGS}
    ordered = sorted(cities, key=lambda c: -cities[c]["n"])
    items = "".join(f'<li><a href="{city_url(lang, CITIES[c][0])}">{esc(city_name(c, lang))}</a></li>' for c in ordered)
    body = f"""<header><strong>{esc(t["brand"])}</strong>{lang_nav(urls, lang)}</header>
<h1>{esc(t["home_h1"])}</h1>
<p class="lead">{esc(t["home_lead"])}</p>
<a class="cta" href="{app_link(lang)}">{esc(t["open_map_home"])}</a>
<h2>{esc(t["cities_h"])}</h2>
<ul class="cities">{items}</ul>
<p class="mut">{esc(t["note"])}</p>"""
    ld = node("WebApplication", name=t["brand"], url=home_url(lang), applicationCategory="TravelApplication",
              operatingSystem="Any", inLanguage=lang, description=t["home_desc"],
              offers=node("Offer", price="0", priceCurrency="ILS"))
    return page(lang, t["home_title"], t["home_desc"], home_url(lang), urls, body, ld)


def render_city(lang, city, info, cities):
    t = TEXT[lang]
    esc = html.escape
    slug = CITIES[city][0]
    name = city_name(city, lang)
    urls = {l: city_url(l, slug) for l in LANGS}
    fmt = {"city": name, "n": info["n"]}
    rows = "".join(
        f'<tr><td>{esc(GROUPS[g][1][lang])}</td><td>{s["n"]}</td></tr>'
        for g, s in info["groups"].items() if s["n"])
    lists = ""
    for g, s in info["groups"].items():
        if not s["rows"]:
            continue
        li = "".join(
            f'<li>{esc(n)}{" · " + esc(st) if st else ""}</li>' for n, st in s["rows"])
        lists += f'<h3>{esc(GROUPS[g][1][lang])}</h3><ul>{li}</ul>'
    near = [c for c in sorted(cities, key=lambda c: -cities[c]["n"]) if c != city][:12]
    nearby = "".join(f'<li><a href="{city_url(lang, CITIES[c][0])}">{esc(city_name(c, lang))}</a></li>' for c in near)
    body = f"""<header><a href="{home_url(lang)}">{esc(t["brand"])}</a>{lang_nav(urls, lang)}</header>
<h1>{esc(t["city_h1"].format(**fmt))}</h1>
<p class="lead">{esc(t["city_lead"].format(**fmt))}</p>
<a class="cta" href="{app_link(lang, info["lat"], info["lon"])}">{esc(t["open_map"].format(**fmt))}</a>
<h2>{esc(t["count_h"])}</h2>
<table><thead><tr><th>{esc(t["col_kind"])}</th><th>{esc(t["col_places"])}</th></tr></thead><tbody>{rows}</tbody></table>
<h2>{esc(t["list_h"])}</h2>
{lists}
<h2>{esc(t["back"])}</h2>
<ul class="cities">{nearby}<li><a href="{home_url(lang)}">…</a></li></ul>
<p class="mut">{esc(t["note"])}</p>"""
    ld = node("BreadcrumbList", itemListElement=[
        node("ListItem", position=1, name=t["brand"], item=home_url(lang)),
        node("ListItem", position=2, name=name, item=city_url(lang, slug))])
    return page(lang, t["city_title"].format(**fmt), t["city_desc"].format(**fmt), city_url(lang, slug), urls, body, ld)


def render_sitemap(cities, lastmod):
    def entry(urls, lang):
        alts = "".join(f'<xhtml:link rel="alternate" hreflang="{l}" href="{u}"/>' for l, u in urls.items())
        alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{urls["he"]}"/>'
        return f"<url><loc>{urls[lang]}</loc><lastmod>{lastmod}</lastmod>{alts}</url>"
    rows = [entry({l: home_url(l) for l in LANGS}, l) for l in LANGS]
    for c in sorted(cities, key=lambda c: CITIES[c][0]):
        urls = {l: city_url(l, CITIES[c][0]) for l in LANGS}
        rows += [entry(urls, l) for l in LANGS]
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            'xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build(out, data_path):
    data = json.loads(data_path.read_text(encoding="utf-8"))
    cities = collect(data["shops"])
    lastmod = str(data.get("updated", ""))[:10] or "2026-01-01"
    for lang in ("ru", "en"):
        write(out / lang / "index.html", render_home(lang, cities))
    for city, info in cities.items():
        for lang in LANGS:
            write(out / prefix(lang) / "c" / CITIES[city][0] / "index.html", render_city(lang, city, info, cities))
    write(out / "sitemap.xml", render_sitemap(cities, lastmod))
    return len(cities)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--out", type=pathlib.Path, default=ROOT)
    ap.add_argument("--data", type=pathlib.Path, default=ROOT / "data" / "shops.json")
    args = ap.parse_args()
    n = build(args.out, args.data)
    print(f"seo: {n} cities x {len(LANGS)} languages, 2 landing pages, sitemap.xml -> {args.out}")
    if n < 30:
        sys.exit("seo: too few cities, the data looks wrong")


if __name__ == "__main__":
    main()
