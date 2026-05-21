"""CSV yemek adlarını Türkçeye çevirip önbellek dosyası oluşturur."""
from food_importer import _read_csv_rows
from food_translator import build_translation_cache, save_cache, _load_cache, COMMON_FOODS_TR


def main():
    rows = _read_csv_rows()
    names = [r["food"] for r in rows]
    print(f"Çevrilecek yemek sayısı: {len(names)}")
    cache = build_translation_cache(names, use_api=True)
    print(f"Önbellek kayıt sayısı: {len(cache)}")
    print(f"Dosya: data/food_names_tr.json")


if __name__ == "__main__":
    main()
