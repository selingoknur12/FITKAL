"""Food and Calories CSV -> fitkal.db yemekler tablosu."""
import csv
import os
import re
import sqlite3
import unicodedata

from food_translator import (
    build_translation_cache,
    translate_category,
    translate_food_name,
    translate_serving,
    turkish_ai_prompt,
    _load_cache,
)

CSV_PATH = os.path.join(os.path.dirname(__file__), "data", "foods_calories.csv")

# Mevcut elle girilmiş kayıtlar CSV ile ezilmesin
PROTECTED_ETIKETS = frozenset({
    "banana", "apple", "granny_smith", "orange", "lemon", "strawberry", "pineapple",
    "grape", "watermelon", "pomegranate", "fig", "pear", "peach", "cherry", "kiwi",
    "mango", "avocado", "tomato", "potato", "carrot", "broccoli", "cauliflower",
    "cucumber", "bell_pepper", "onion", "garlic", "lettuce", "corn", "zucchini",
    "mushroom", "eggplant", "scrambled_eggs", "fried_egg", "french_loaf", "bagel",
    "cheese", "olive", "honey", "menemen", "pizza", "hamburger", "cheeseburger",
    "hotdog", "sandwich", "doner", "lahmacun", "pide", "kebab", "kofte", "rice",
    "spaghetti", "carbonara", "lentil_soup", "chicken_soup", "chicken", "fish",
    "meat_loaf", "potpie", "burrito", "potato_salad", "salad", "fries", "ice_cream",
    "doughnut", "muffin", "baklava", "chocolate", "cookie", "water_bottle",
    "soda_bottle", "coffee_mug", "teapot", "milk_can", "ayran", "orange_juice",
    "beer_bottle", "chips", "cereal", "instant_noodles", "pop_bottle", "pretzel",
})

CATEGORY_RULES = [
    ("Fast Food", (
        "mcdonald", "burger king", "wendy", "whopper", "nugget", "subway", "kfc",
        "zinger", "filet-o-fish", "big mac", "cheeseburger", "hot dog", "french fries",
        "nachos", "poutine", "burrito", "taco", "fajita",
    )),
    ("İçecek", (
        "juice", "coffee", "tea", "beer", "wine", "milk", "soda", "cola", "water",
        "lemonade", "smoothie", "shake", "latte", "espresso",
    )),
    ("Tatlı", (
        "cake", "cookie", "chocolate", "ice cream", "donut", "muffin", "brownie",
        "pudding", "candy", "honey", "jam", "syrup", "baklava", "pie", "tart",
    )),
    ("Meyve", (
        "apple", "banana", "orange", "berry", "grape", "melon", "mango", "peach",
        "pear", "plum", "cherry", "kiwi", "pineapple", "strawberry", "blueberry",
        "raspberry", "coconut", "fig", "date", "pomegranate", "apricot",
    )),
    ("Sebze", (
        "broccoli", "carrot", "tomato", "potato", "onion", "garlic", "lettuce",
        "cabbage", "spinach", "pepper", "cucumber", "zucchini", "eggplant", "celery",
        "asparagus", "artichoke", "beet", "kale", "mushroom", "corn", "bean", "pea",
    )),
    ("Et & Balık", (
        "chicken", "beef", "pork", "lamb", "turkey", "ham", "bacon", "sausage",
        "steak", "fish", "salmon", "tuna", "shrimp", "crab", "meat", "liver",
    )),
    ("Tahıl & Baklagil", (
        "rice", "bread", "pasta", "noodle", "oat", "wheat", "flour", "quinoa",
        "barley", "couscous", "lentil", "bean", "chickpea", "cereal", "cracker",
    )),
    ("Yağ & Sos", ("oil", "butter", "margarine", "mayonnaise", "dressing", "sauce")),
]


def _slugify(name: str) -> str:
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode("ascii")
    s = s.lower().strip()
    s = re.sub(r"[^a-z0-9]+", "_", s)
    return s.strip("_") or "food"


def _parse_calories(raw: str) -> int | None:
    m = re.search(r"(\d+(?:\.\d+)?)", raw or "")
    return int(float(m.group(1))) if m else None


def _parse_grams(serving: str) -> float | None:
    if not serving:
        return None
    m = re.search(r"\((\d+(?:\.\d+)?)\s*g\)", serving, re.I)
    if m:
        return float(m.group(1))
    m = re.search(r"(\d+(?:\.\d+)?)\s*grams?\b", serving, re.I)
    if m:
        return float(m.group(1))
    m = re.search(r"(\d+(?:\.\d+)?)\s*ml\b", serving, re.I)
    if m:
        return float(m.group(1))
    return None


def _calories_per_100g(cal: int, grams: float | None) -> int:
    if grams and grams > 0:
        return max(1, int(round(cal * 100.0 / grams)))
    return max(1, cal)


def _estimate_macros(kalori: int) -> tuple[int, int, int]:
    if kalori <= 80:
        return max(1, kalori // 20), max(1, kalori // 5), 0
    if kalori >= 350:
        return max(5, kalori // 25), max(5, kalori // 12), max(5, kalori // 9)
    return max(2, kalori // 30), max(5, kalori // 8), max(1, kalori // 15)


def _categorize(food_name: str) -> str:
    low = food_name.lower()
    for cat, keywords in CATEGORY_RULES:
        if any(k in low for k in keywords):
            return cat
    return "Genel"


def _read_csv_rows():
    if not os.path.isfile(CSV_PATH):
        return []
    rows = []
    with open(CSV_PATH, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            food = (row.get("Food") or "").strip()
            if not food:
                continue
            rows.append({
                "food": food,
                "serving": (row.get("Serving") or "").strip(),
                "calories_raw": (row.get("Calories") or "").strip(),
            })
    return rows


def build_records_from_csv(ensure_cache: bool = True):
    rows = _read_csv_rows()
    cache = _load_cache()
    if ensure_cache and rows:
        names = [r["food"] for r in rows]
        missing = [n for n in names if n not in cache]
        if missing:
            cache = build_translation_cache(names, use_api=True)

    seen_slugs = set(PROTECTED_ETIKETS)
    records = []

    for row in rows:
        cal = _parse_calories(row["calories_raw"])
        if cal is None:
            continue

        grams = _parse_grams(row["serving"])
        kalori = _calories_per_100g(cal, grams)
        protein, karb, yag = _estimate_macros(kalori)
        kategori_en = _categorize(row["food"])
        kategori = translate_category(kategori_en)
        ad_tr = translate_food_name(row["food"], cache)
        porsiyon_tr = translate_serving(row["serving"])

        base = _slugify(row["food"])
        etiket = base
        n = 2
        while etiket in seen_slugs:
            etiket = f"{base}_{n}"
            n += 1
        seen_slugs.add(etiket)

        arama = (
            f"{ad_tr.lower()} {row['food'].lower()} "
            f"{etiket.replace('_', ' ')} {kategori.lower()}"
        )
        ai_prompt = turkish_ai_prompt(ad_tr, kategori)

        records.append((
            etiket,
            ad_tr,
            kategori,
            kalori,
            protein,
            karb,
            yag,
            ai_prompt,
            arama,
            porsiyon_tr,
        ))
    return records


def import_csv_to_db(conn: sqlite3.Connection) -> int:
    records = build_records_from_csv()
    if not records:
        return 0

    cur = conn.cursor()
    updated = 0
    for rec in records:
        etiket = rec[0]
        if etiket in PROTECTED_ETIKETS:
            continue
        cur.execute(
            """INSERT INTO yemekler
               (etiket, turkce_ad, kategori, kalori, protein, karbonhidrat, yag,
                ai_prompt, arama, porsiyon)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT(etiket) DO UPDATE SET
                 turkce_ad=excluded.turkce_ad,
                 kategori=excluded.kategori,
                 kalori=excluded.kalori,
                 protein=excluded.protein,
                 karbonhidrat=excluded.karbonhidrat,
                 yag=excluded.yag,
                 ai_prompt=excluded.ai_prompt,
                 arama=excluded.arama,
                 porsiyon=excluded.porsiyon""",
            rec,
        )
        updated += 1
    return updated


def count_csv_records():
    return len(build_records_from_csv())
