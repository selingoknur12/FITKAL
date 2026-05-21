import sqlite3
import os

from food_importer import import_csv_to_db

# (etiket, turkce_ad, kategori, kalori, protein, karb, yag, ai_prompt, arama)
YEMEKLER = [
    # MEYVELER
    ("banana", "Muz", "Meyve", 89, 1, 23, 0, "a photo of a yellow banana fruit", "muz banana meyve"),
    ("apple", "Elma", "Meyve", 52, 0, 14, 0, "a photo of a red apple fruit", "elma apple meyve"),
    ("granny_smith", "Yeşil Elma", "Meyve", 52, 0, 14, 0, "a photo of a green apple fruit", "yesil elma green apple"),
    ("orange", "Portakal", "Meyve", 47, 1, 12, 0, "a photo of an orange citrus fruit", "portakal orange meyve"),
    ("lemon", "Limon", "Meyve", 29, 1, 9, 0, "a photo of a lemon citrus fruit", "limon lemon"),
    ("strawberry", "Çilek", "Meyve", 32, 1, 8, 0, "a photo of fresh strawberries", "cilek strawberry meyve"),
    ("pineapple", "Ananas", "Meyve", 50, 1, 13, 0, "a photo of a pineapple fruit", "ananas pineapple"),
    ("grape", "Üzüm", "Meyve", 67, 1, 18, 0, "a photo of grapes fruit bunch", "uzum grape"),
    ("watermelon", "Karpuz", "Meyve", 30, 1, 8, 0, "a photo of watermelon slice", "karpuz watermelon"),
    ("pomegranate", "Nar", "Meyve", 83, 2, 19, 1, "a photo of pomegranate fruit", "nar pomegranate"),
    ("fig", "İncir", "Meyve", 74, 1, 19, 0, "a photo of fig fruit", "incir fig"),
    ("pear", "Armut", "Meyve", 57, 0, 15, 0, "a photo of a pear fruit", "armut pear"),
    ("peach", "Şeftali", "Meyve", 39, 1, 10, 0, "a photo of a peach fruit", "seftali peach"),
    ("cherry", "Kiraz", "Meyve", 50, 1, 12, 0, "a photo of cherries", "kiraz cherry"),
    ("kiwi", "Kivi", "Meyve", 61, 1, 15, 1, "a photo of kiwi fruit", "kivi kiwi"),
    ("mango", "Mango", "Meyve", 60, 1, 15, 0, "a photo of mango fruit", "mango"),
    ("avocado", "Avokado", "Meyve", 160, 2, 9, 15, "a photo of avocado", "avokado"),
    # SEBZELER
    ("tomato", "Domates", "Sebze", 18, 1, 4, 0, "a photo of tomato vegetable", "domates tomato"),
    ("potato", "Patates", "Sebze", 77, 2, 17, 0, "a photo of potato", "patates potato"),
    ("carrot", "Havuç", "Sebze", 41, 1, 10, 0, "a photo of carrot vegetable", "havuc carrot"),
    ("broccoli", "Brokoli", "Sebze", 34, 3, 7, 0, "a photo of broccoli vegetable", "brokoli broccoli"),
    ("cauliflower", "Karnabahar", "Sebze", 25, 2, 5, 0, "a photo of cauliflower", "karnabahar"),
    ("cucumber", "Salatalık", "Sebze", 15, 1, 4, 0, "a photo of cucumber", "salatalik cucumber"),
    ("bell_pepper", "Biber", "Sebze", 20, 1, 5, 0, "a photo of bell pepper", "biber pepper"),
    ("onion", "Soğan", "Sebze", 40, 1, 9, 0, "a photo of onion", "sogan onion"),
    ("garlic", "Sarımsak", "Sebze", 149, 6, 33, 1, "a photo of garlic", "sarimsak"),
    ("lettuce", "Marul / Salata", "Sebze", 15, 1, 3, 0, "a photo of lettuce salad", "marul salata lettuce"),
    ("corn", "Mısır", "Sebze", 86, 3, 19, 1, "a photo of corn cob", "misir corn"),
    ("zucchini", "Kabak", "Sebze", 17, 1, 3, 0, "a photo of zucchini", "kabak zucchini"),
    ("mushroom", "Mantar", "Sebze", 22, 3, 3, 0, "a photo of mushrooms", "mantar mushroom"),
    ("eggplant", "Patlıcan", "Sebze", 25, 1, 6, 0, "a photo of eggplant", "patlican"),
    # KAHVALTI & TEMEL
    ("scrambled_eggs", "Yumurta", "Kahvaltı", 150, 10, 1, 11, "a photo of scrambled eggs breakfast", "yumurta egg kahvalti"),
    ("fried_egg", "Sahanda Yumurta", "Kahvaltı", 190, 13, 1, 15, "a photo of fried egg", "yumurta sahanda"),
    ("french_loaf", "Ekmek", "Kahvaltı", 270, 9, 50, 1, "a photo of bread loaf", "ekmek bread"),
    ("bagel", "Simit", "Kahvaltı", 250, 10, 50, 5, "a photo of Turkish simit bagel", "simit bagel"),
    ("cheese", "Peynir", "Kahvaltı", 350, 25, 2, 28, "a photo of cheese", "peynir cheese"),
    ("olive", "Zeytin", "Kahvaltı", 115, 1, 6, 11, "a photo of olives", "zeytin olive"),
    ("honey", "Bal", "Kahvaltı", 304, 0, 82, 0, "a photo of honey", "bal honey"),
    ("menemen", "Menemen", "Kahvaltı", 120, 7, 6, 8, "a photo of Turkish menemen eggs", "menemen"),
    # YEMEKLER
    ("pizza", "Pizza", "Yemek", 266, 11, 33, 10, "a photo of pizza slice", "pizza"),
    ("hamburger", "Hamburger", "Yemek", 250, 13, 31, 10, "a photo of hamburger", "hamburger burger"),
    ("cheeseburger", "Çizburger", "Yemek", 263, 15, 30, 12, "a photo of cheeseburger", "cizburger cheeseburger"),
    ("hotdog", "Sosisli", "Yemek", 290, 10, 28, 18, "a photo of hot dog", "sosisli hotdog"),
    ("sandwich", "Sandviç", "Yemek", 250, 8, 35, 10, "a photo of sandwich", "sandvic"),
    ("doner", "Döner", "Yemek", 230, 20, 5, 15, "a photo of Turkish doner kebab", "doner kebab"),
    ("lahmacun", "Lahmacun", "Yemek", 220, 9, 25, 8, "a photo of Turkish lahmacun", "lahmacun"),
    ("pide", "Pide", "Yemek", 250, 10, 45, 5, "a photo of Turkish pide bread", "pide"),
    ("kebab", "Şiş Kebap", "Yemek", 240, 22, 3, 16, "a photo of grilled shish kebab", "sis kebab"),
    ("kofte", "Köfte", "Yemek", 250, 18, 8, 17, "a photo of Turkish meatballs kofte", "kofte"),
    ("rice", "Pilav", "Yemek", 130, 3, 28, 0, "a photo of rice pilaf", "pilav rice"),
    ("spaghetti", "Makarna / Spagetti", "Yemek", 158, 6, 31, 1, "a photo of spaghetti pasta", "makarna spagetti pasta"),
    ("carbonara", "Kremalı Makarna", "Yemek", 350, 12, 55, 10, "a photo of creamy pasta", "kremali makarna"),
    ("lentil_soup", "Mercimek Çorbası", "Yemek", 56, 5, 8, 1, "a photo of lentil soup", "mercimek corbasi"),
    ("chicken_soup", "Tavuk Çorbası", "Yemek", 40, 4, 4, 1, "a photo of chicken soup", "tavuk corbasi"),
    ("chicken", "Tavuk", "Yemek", 165, 31, 0, 4, "a photo of grilled chicken", "tavuk chicken"),
    ("fish", "Balık", "Yemek", 120, 20, 0, 4, "a photo of cooked fish", "balik fish"),
    ("meat_loaf", "Et Yemeği", "Yemek", 250, 18, 5, 18, "a photo of cooked meat dish", "et"),
    ("potpie", "Börek", "Yemek", 220, 10, 25, 12, "a photo of Turkish borek pastry", "borek"),
    ("burrito", "Dürüm", "Yemek", 206, 12, 25, 8, "a photo of wrap durum", "durum wrap"),
    ("potato_salad", "Patates Salatası", "Yemek", 143, 2, 15, 8, "a photo of potato salad", "patates salatasi"),
    ("salad", "Yeşil Salata", "Yemek", 25, 2, 4, 0, "a photo of green salad bowl", "salata"),
    ("fries", "Patates Kızartması", "Yemek", 312, 4, 41, 15, "a photo of french fries", "patates kizartmasi"),
    # TATLILAR
    ("ice_cream", "Dondurma", "Tatlı", 207, 4, 24, 11, "a photo of ice cream", "dondurma"),
    ("doughnut", "Donut", "Tatlı", 452, 5, 51, 25, "a photo of donut", "donut"),
    ("muffin", "Kek / Muffin", "Tatlı", 377, 5, 54, 16, "a photo of muffin cake", "kek muffin pasta"),
    ("baklava", "Baklava", "Tatlı", 430, 5, 50, 24, "a photo of Turkish baklava", "baklava"),
    ("chocolate", "Çikolata", "Tatlı", 546, 5, 60, 31, "a photo of chocolate bar", "cikolata chocolate"),
    ("cookie", "Kurabiye", "Tatlı", 488, 6, 68, 22, "a photo of cookies", "kurabiye cookie"),
    # İÇECEKLER
    ("water_bottle", "Su", "İçecek", 0, 0, 0, 0, "a photo of water bottle", "su water"),
    ("soda_bottle", "Kola / Gazlı İçecek", "İçecek", 42, 0, 10, 0, "a photo of soda cola can bottle", "kola gazli icecek cola"),
    ("coffee_mug", "Kahve", "İçecek", 2, 0, 0, 0, "a photo of coffee cup", "kahve coffee"),
    ("teapot", "Çay", "İçecek", 1, 0, 0, 0, "a photo of Turkish tea glass", "cay tea"),
    ("milk_can", "Süt", "İçecek", 42, 3, 5, 1, "a photo of milk glass bottle", "sut milk"),
    ("ayran", "Ayran", "İçecek", 37, 2, 3, 2, "a photo of ayran yogurt drink", "ayran"),
    ("orange_juice", "Portakal Suyu", "İçecek", 45, 1, 10, 0, "a photo of orange juice", "portakal suyu"),
    ("beer_bottle", "Bira", "İçecek", 43, 0, 4, 0, "a photo of beer bottle", "bira beer"),
    # PAKETLİ
    ("chips", "Cips", "Paketli", 536, 7, 53, 34, "a photo of potato chips bag", "cips chips paket"),
    ("cereal", "Kahvaltılık Gevrek", "Paketli", 379, 8, 84, 2, "a photo of cereal box", "gevrek cereal"),
    ("instant_noodles", "Hazır Noodle", "Paketli", 450, 9, 60, 18, "a photo of instant noodles package", "noodle hazir"),
    ("pop_bottle", "Şişe İçecek", "Paketli", 45, 0, 11, 0, "a photo of plastic drink bottle", "icecek sise"),
    ("pretzel", "Kraker / Tuzlu Atıştırmalık", "Paketli", 380, 10, 80, 3, "a photo of crackers snack", "kraker atistirmalik"),
]


def init_db():
    conn = sqlite3.connect("fitkal.db")
    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS yemekler (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        etiket TEXT UNIQUE NOT NULL,
        turkce_ad TEXT NOT NULL,
        kategori TEXT NOT NULL,
        kalori INTEGER NOT NULL,
        protein INTEGER NOT NULL,
        karbonhidrat INTEGER NOT NULL,
        yag INTEGER NOT NULL,
        ai_prompt TEXT,
        arama TEXT
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS gecmis (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        yemek_ad TEXT,
        porsiyon REAL,
        toplam_kalori INTEGER,
        tarih TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
    """)

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS kullanici (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        boy INTEGER,
        kilo INTEGER,
        yas INTEGER,
        cinsiyet TEXT,
        hedef_kalori INTEGER
    )
    """)

    for col, typedef in [("ai_prompt", "TEXT"), ("arama", "TEXT"), ("porsiyon", "TEXT")]:
        try:
            cursor.execute(f"ALTER TABLE yemekler ADD COLUMN {col} {typedef}")
        except sqlite3.OperationalError:
            pass

    cursor.executemany(
        """INSERT INTO yemekler
           (etiket, turkce_ad, kategori, kalori, protein, karbonhidrat, yag, ai_prompt, arama)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
           ON CONFLICT(etiket) DO UPDATE SET
             turkce_ad=excluded.turkce_ad,
             kategori=excluded.kategori,
             kalori=excluded.kalori,
             protein=excluded.protein,
             karbonhidrat=excluded.karbonhidrat,
             yag=excluded.yag,
             ai_prompt=excluded.ai_prompt,
             arama=excluded.arama""",
        YEMEKLER,
    )

    csv_added = import_csv_to_db(conn)

    conn.commit()
    conn.close()
    return csv_added


if __name__ == "__main__":
    csv_added = init_db()
    conn = sqlite3.connect("fitkal.db")
    total = conn.execute("SELECT COUNT(*) FROM yemekler").fetchone()[0]
    conn.close()
    print(f"Veritabanı güncellendi: {len(YEMEKLER)} temel yemek + {csv_added} CSV kaydı.")
    print(f"Toplam: {total} yemek.")
