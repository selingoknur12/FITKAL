import os
import sqlite3

import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

# En iyi eşleşme bu oranın üstündeyse kabul et (sınıf sayısına göre ayarlı)
MIN_SCORE = 0.04
# İkinci en iyiden en az bu kadar önde olmalı (karışıklığı azaltır)
MIN_MARGIN = 1.12


class FoodModelHandler:
    """CLIP: fotoğrafı doğrudan veritabanındaki yemeklerle eşleştirir."""

    def __init__(self):
        self.model = None
        self.processor = None
        self.foods = []
        self.text_features = None
        self._ready = False

    def _load_clip(self):
        if self.model is not None:
            return
        model_name = os.environ.get("CLIP_MODEL", "openai/clip-vit-base-patch32")
        self.model = CLIPModel.from_pretrained(model_name)
        self.processor = CLIPProcessor.from_pretrained(model_name)
        self.model.eval()

    def _load_foods(self):
        if self.foods:
            return
        conn = sqlite3.connect("fitkal.db")
        conn.row_factory = sqlite3.Row
        rows = conn.execute(
            """SELECT etiket, turkce_ad, kategori, kalori, protein,
                      karbonhidrat, yag, ai_prompt, arama
               FROM yemekler ORDER BY id"""
        ).fetchall()
        conn.close()

        self.foods = []
        for r in rows:
            prompt = r["ai_prompt"] or f"a photo of {r['turkce_ad']}, {r['kategori']} food"
            self.foods.append({
                "etiket": r["etiket"],
                "turkce_ad": r["turkce_ad"],
                "kategori": r["kategori"],
                "kalori": r["kalori"],
                "protein": r["protein"],
                "karbonhidrat": r["karbonhidrat"],
                "yag": r["yag"],
                "prompt": prompt,
            })

    def _build_text_index(self):
        if self._ready:
            return
        self._load_clip()
        self._load_foods()
        if not self.foods:
            raise RuntimeError("Veritabanında yemek yok. database.py çalıştırın.")

        texts = [f["prompt"] for f in self.foods]
        inputs = self.processor(text=texts, return_tensors="pt", padding=True, truncation=True)

        with torch.no_grad():
            feats = self.model.get_text_features(**inputs)
            feats = feats / feats.norm(dim=-1, keepdim=True)

        self.text_features = feats
        self._ready = True

    def predict_food(self, img_path):
        try:
            img_path = os.path.abspath(img_path)
            if not os.path.isfile(img_path):
                return {"success": False, "error": "Görüntü dosyası bulunamadı."}

            self._build_text_index()

            image = Image.open(img_path).convert("RGB")
            inputs = self.processor(images=image, return_tensors="pt")

            with torch.no_grad():
                img_feat = self.model.get_image_features(**inputs)
                img_feat = img_feat / img_feat.norm(dim=-1, keepdim=True)
                scores = (img_feat @ self.text_features.T).squeeze(0)
                probs = torch.softmax(scores * 5.0, dim=0)

            top_probs, top_idx = probs.topk(min(5, len(self.foods)))
            top_probs = top_probs.tolist()
            top_idx = top_idx.tolist()

            best_i = top_idx[0]
            best_score = top_probs[0]
            second_score = top_probs[1] if len(top_probs) > 1 else 0.0

            if best_score < MIN_SCORE:
                alts = [self.foods[i]["turkce_ad"] for i in top_idx[:3]]
                return {
                    "success": False,
                    "error": f"Emin değilim. Elle Giriş'ten seç: {', '.join(alts)}",
                    "alternatives": alts,
                }

            if second_score > 0 and best_score < second_score * MIN_MARGIN:
                alts = [self.foods[i]["turkce_ad"] for i in top_idx[:3]]
                return {
                    "success": False,
                    "error": (
                        f"Birden fazla ihtimal var: {', '.join(alts)}. "
                        "Elle Giriş sekmesinden doğru olanı seç."
                    ),
                    "alternatives": alts,
                }

            food = self.foods[best_i]
            return {
                "success": True,
                "food_name": food["turkce_ad"],
                "confidence": best_score,
                "original_name": food["etiket"],
                "detector": "clip-ai",
                "category": food["kategori"],
                "calories_per_100g": food["kalori"],
                "protein": food["protein"],
                "carbs": food["karbonhidrat"],
                "fat": food["yag"],
                "alternatives": [self.foods[i]["turkce_ad"] for i in top_idx[1:4]],
            }

        except Exception as e:
            return {"success": False, "error": f"Yapay zeka hatası: {str(e)}"}
