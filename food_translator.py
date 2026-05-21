"""Yemek adı ve porsiyon metinlerini Türkçeye çevirir (önbellekli)."""
import json
import os
import re
import time

CACHE_PATH = os.path.join(os.path.dirname(__file__), "data", "food_names_tr.json")

CATEGORY_TR = {
    "Fast Food": "Hızlı Yemek",
    "İçecek": "İçecek",
    "Tatlı": "Tatlı",
    "Meyve": "Meyve",
    "Sebze": "Sebze",
    "Et & Balık": "Et ve Balık",
    "Tahıl & Baklagil": "Tahıl ve Baklagil",
    "Yağ & Sos": "Yağ ve Sos",
    "Genel": "Genel",
}

# Porsiyon ifadeleri (gram/ml sayıları korunur)
SERVING_PATTERNS = [
    (r"\b tbsp, chopped\b", " yemek kaşığı, doğranmış"),
    (r"\b tbsp\b", " yemek kaşığı"),
    (r"\b tsp\b", " çay kaşığı"),
    (r"\b cup, raw\b", " bardak, çiğ"),
    (r"\b cup\b", " bardak"),
    (r"\b oz\.\b", " ons"),
    (r"\b oz\b", " ons"),
    (r"\b grams?\b", " gram"),
    (r"\b ml\b", " ml"),
    (r"\b cal\b", " kal"),
    (r"\b serving\b", " porsiyon"),
    (r"\b sandwich\b", " sandviç"),
    (r"\b burger\b", " burger"),
    (r"\b patty\b", " köfte"),
    (r"\b piece\b", " parça"),
    (r"\b nugget\b", " nugget"),
    (r"\b wing\b", " kanat"),
    (r"\b roll\b", " rulo"),
    (r"\b stick\b", " çubuk"),
    (r"\b sticks\b", " çubuk"),
    (r"\b ring\b", " halka"),
    (r"\b rings\b", " halka"),
    (r"\b chip\b", " cips"),
    (r"\b chips\b", " cips"),
    (r"\b nachos\b", " nachos"),
    (r"\b head\b", " baş"),
    (r"\b leaf\b", " yaprak"),
    (r"\b leaves\b", " yaprak"),
    (r"\b spear\b", " sap"),
    (r"\b sprout\b", " filiz"),
    (r"\b stalk\b", " sap"),
    (r"\b bulb\b", " soğan"),
    (r"\b clove\b", " diş"),
    (r"\b bunch\b", " demet"),
    (r"\b floweret\b", " çiçek"),
    (r"\b pod\b", " bakla"),
    (r"\b sheet\b", " yaprağı"),
    (r"\b waffle\b", " waffle"),
    (r"\b tortilla\b", " tortilla"),
    (r"\b cracker\b", " kraker"),
    (r"\b cookie\b", " kurabiye"),
    (r"\b hot dog\b", " sosisli"),
    (r"\b salad\b", " salata"),
    (r"\b wrap\b", " dürüm"),
    (r"\b bottle\b", " şişe"),
    (r"\b can\b", " kutu"),
    (r"\b glass\b", " bardak"),
    (r"\b slice\b", " dilim"),
    (r"\b fillet\b", " fileto"),
    (r"\b fillets\b", " fileto"),
]

# Sık geçen yemek adları (çeviri API’si olmadan da çalışır)
COMMON_FOODS_TR = {
    "Artichoke": "Enginar",
    "Arugula": "Roka",
    "Asparagus": "Kuşkonmaz",
    "Aubergine": "Patlıcan",
    "Beetroot": "Pancar",
    "Bell Pepper": "Dolmalık Biber",
    "Black Olives": "Siyah Zeytin",
    "Broccoli": "Brokoli",
    "Brussels Sprouts": "Brüksel Lahanası",
    "Cabbage": "Lahana",
    "Capsicum": "Biber",
    "Carrot": "Havuç",
    "Cauliflower": "Karnabahar",
    "Celery": "Kereviz",
    "Cherry Tomato": "Çeri Domates",
    "Corn": "Mısır",
    "Courgette": "Kabak",
    "Cucumber": "Salatalık",
    "Eggplant": "Patlıcan",
    "Garlic": "Sarımsak",
    "Lettuce": "Marul",
    "Mushrooms": "Mantar",
    "Onion": "Soğan",
    "Potato": "Patates",
    "Tomato": "Domates",
    "Banana": "Muz",
    "Apple": "Elma",
    "Orange": "Portakal",
    "Strawberry": "Çilek",
    "Grape": "Üzüm",
    "Watermelon": "Karpuz",
    "Pineapple": "Ananas",
    "Avocado": "Avokado",
    "Chicken Breast": "Tavuk Göğsü",
    "Chicken Wings": "Tavuk Kanat",
    "Hamburger": "Hamburger",
    "Cheeseburger": "Çizburger",
    "Hot Dog": "Sosisli",
    "French Fries": "Patates Kızartması",
    "Pizza": "Pizza",
    "Lasagna": "Lazanya",
    "Spaghetti": "Spagetti",
    "Rice": "Pilav",
    "Fish and Chips": "Balık ve Patates",
    "Ice Cream": "Dondurma",
    "Chocolate": "Çikolata",
    "Coffee": "Kahve",
    "Tea": "Çay",
    "Milk": "Süt",
    "Beer": "Bira",
    "Whopper": "Whopper",
    "Big Mac": "Big Mac",
    "French Fries": "Patates Kızartması",
    "Onion Rings": "Soğan Halkası",
    "Veggie Burger": "Vejetaryen Burger",
    "Tuna": "Ton Balığı",
    "Turkey": "Hindi",
    "Salmon": "Somon",
    "Quinoa": "Kinoa",
    "Olive Oil": "Zeytinyağı",
    "Butter": "Tereyağı",
    "Honey": "Bal",
    "Egg": "Yumurta",
    "Bread": "Ekmek",
    "Cheese": "Peynir",
    "Yogurt": "Yoğurt",
    "Falafel": "Falafel",
    "Hummus": "Humus",
    "Baklava": "Baklava",
    "Doner": "Döner",
    "Kebab": "Kebap",
}


def _load_cache() -> dict:
    if os.path.isfile(CACHE_PATH):
        with open(CACHE_PATH, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_cache(cache: dict) -> None:
    os.makedirs(os.path.dirname(CACHE_PATH), exist_ok=True)
    with open(CACHE_PATH, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def translate_category(category: str) -> str:
    return CATEGORY_TR.get(category, category)


def translate_serving(serving: str) -> str:
    if not serving:
        return serving
    text = serving
    for pattern, repl in SERVING_PATTERNS:
        text = re.sub(pattern, repl, text, flags=re.I)
    return text


def translate_food_name(en_name: str, cache: dict | None = None) -> str:
    if not en_name:
        return en_name
    if en_name in COMMON_FOODS_TR:
        return COMMON_FOODS_TR[en_name]
    if cache is None:
        cache = _load_cache()
    if en_name in cache:
        return cache[en_name]
    return en_name


def build_translation_cache(food_names: list[str], use_api: bool = True) -> dict:
    """Eksik yemek adlarını çevirip JSON önbelleğe yazar."""
    cache = _load_cache()
    cache.update(COMMON_FOODS_TR)

    missing = sorted({n for n in food_names if n and n not in cache})
    if not missing:
        save_cache(cache)
        return cache

    if not use_api:
        for name in missing:
            cache[name] = name
        save_cache(cache)
        return cache

    try:
        from deep_translator import GoogleTranslator
    except ImportError:
        for name in missing:
            cache[name] = name
        save_cache(cache)
        return cache

    translators = []
    try:
        from deep_translator import GoogleTranslator
        translators.append(GoogleTranslator(source="en", target="tr"))
    except ImportError:
        pass
    try:
        from deep_translator import MyMemoryTranslator
        translators.append(MyMemoryTranslator(source="english", target="turkish"))
    except Exception:
        pass

    if not translators:
        for name in missing:
            cache[name] = name
        save_cache(cache)
        return cache

    batch_size = 25
    for i in range(0, len(missing), batch_size):
        batch = missing[i : i + batch_size]
        done = False
        for translator in translators:
            try:
                if hasattr(translator, "translate_batch"):
                    translated = translator.translate_batch(batch)
                else:
                    translated = [translator.translate(x) for x in batch]
                for en, tr in zip(batch, translated):
                    cache[en] = (tr or en).strip()
                done = True
                break
            except Exception:
                continue
        if not done:
            for en in batch:
                cache[en] = en
        save_cache(cache)
        time.sleep(0.15)

    return cache


def turkish_ai_prompt(food_tr: str, category_tr: str) -> str:
    """CLIP için İngilizce + Türkçe ipucu."""
    cat_en = {
        "Hızlı Yemek": "fast food",
        "İçecek": "drink beverage",
        "Tatlı": "dessert sweet",
        "Meyve": "fruit",
        "Sebze": "vegetable",
        "Et ve Balık": "meat fish protein",
        "Tahıl ve Baklagil": "grain legume",
        "Yağ ve Sos": "oil sauce",
        "Genel": "food meal",
    }.get(category_tr, "food")
    return f"a photo of {food_tr}, {cat_en}"
