from flask import Flask, render_template, request, jsonify
import os
import sqlite3
from model_handler import FoodModelHandler
from werkzeug.utils import secure_filename
from database import init_db

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB limit

init_db()
_model_handler = None


def get_model_handler():
    global _model_handler
    if _model_handler is None:
        _model_handler = FoodModelHandler()
    return _model_handler

def get_db_connection():
    conn = sqlite3.connect('fitkal.db')
    conn.row_factory = sqlite3.Row
    return conn

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/predict', methods=['POST'])
def predict():
    if 'file' not in request.files:
        return jsonify({"success": False, "error": "Dosya yüklenmedi"})
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({"success": False, "error": "Dosya seçilmedi"})

    if file:
        os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
        filename = secure_filename(file.filename) or 'upload.jpg'
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(filepath)

        try:
            result = get_model_handler().predict_food(filepath)
        except Exception as e:
            return jsonify({"success": False, "error": f"Analiz hatası: {str(e)}"})
        
        if result["success"]:
            kalori = result.get("calories_per_100g", 150)
            comment = "✅ Dengeli öğün" if kalori < 250 else "⚠️ Biraz yüksek kalorili"

            return jsonify({
                "success": True,
                "food_name": result["food_name"],
                "category": result.get("category", "Genel"),
                "calories": kalori,
                "protein": result.get("protein", 5),
                "carbs": result.get("carbs", 20),
                "fat": result.get("fat", 5),
                "comment": comment,
                "confidence": result["confidence"],
                "detector": result.get("detector", "clip-ai"),
                "alternatives": result.get("alternatives", []),
                "image_path": filepath,
            })
        
        resp = {
            "success": False,
            "error": result.get("error", "Yemek tanımlanamadı"),
        }
        if result.get("alternatives"):
            resp["alternatives"] = result["alternatives"]
        return jsonify(resp)

@app.route('/save_log', methods=['POST'])
def save_log():
    data = request.json
    conn = get_db_connection()
    conn.execute(
        'INSERT INTO gecmis (yemek_ad, porsiyon, toplam_kalori) VALUES (?, ?, ?)',
        (data['food_name'], data['portion'], data['total_calories'])
    )
    conn.commit()
    conn.close()
    return jsonify({"success": True})

@app.route('/history')
def history():
    conn = get_db_connection()
    logs = conn.execute('SELECT * FROM gecmis ORDER BY tarih DESC LIMIT 10').fetchall()
    conn.close()
    return jsonify([dict(row) for row in logs])

@app.route('/user_info', methods=['GET', 'POST'])
def user_info():
    conn = get_db_connection()
    if request.method == 'POST':
        data = request.json or {}
        try:
            boy = int(data.get('boy', 0))
            kilo = int(data.get('kilo', 0))
            yas = int(data.get('yas', 0))
            cinsiyet = data.get('cinsiyet', 'erkek')
        except (TypeError, ValueError):
            conn.close()
            return jsonify({"success": False, "error": "Geçersiz profil bilgisi"}), 400

        if boy <= 0 or kilo <= 0 or yas <= 0:
            conn.close()
            return jsonify({"success": False, "error": "Boy, kilo ve yaş pozitif olmalı"}), 400
        
        # BMR Hesaplama (Harris-Benedict Denklemi)
        if cinsiyet == 'erkek':
            bmr = 88.362 + (13.397 * kilo) + (4.799 * boy) - (5.677 * yas)
        else:
            bmr = 447.593 + (9.247 * kilo) + (3.098 * boy) - (4.330 * yas)
        
        # Normal düzeye gelmek için kalori (Zayıflama hedefli %15 açık)
        hedef_kalori = int(bmr * 1.2 * 0.85) 
        
        conn.execute('DELETE FROM kullanici') # Tek kullanıcı tutuyoruz
        conn.execute(
            'INSERT INTO kullanici (boy, kilo, yas, cinsiyet, hedef_kalori) VALUES (?, ?, ?, ?, ?)',
            (boy, kilo, yas, cinsiyet, hedef_kalori)
        )
        conn.commit()
        conn.close()
        return jsonify({"success": True, "hedef_kalori": hedef_kalori})
    
    user = conn.execute('SELECT * FROM kullanici LIMIT 1').fetchone()
    conn.close()
    return jsonify(dict(user) if user else {"hedef_kalori": 2000})

@app.route('/search_food', methods=['GET'])
def search_food():
    query = request.args.get('q', '').strip()
    conn = get_db_connection()
    foods = conn.execute(
        '''SELECT turkce_ad, kalori, protein, karbonhidrat, yag, porsiyon FROM yemekler
           WHERE turkce_ad LIKE ? OR etiket LIKE ? OR kategori LIKE ? OR arama LIKE ?
           ORDER BY turkce_ad LIMIT 30''',
        ('%' + query + '%', '%' + query + '%', '%' + query + '%', '%' + query + '%'),
    ).fetchall()
    conn.close()
    return jsonify([dict(row) for row in foods])

@app.route('/clear_history', methods=['POST'])
def clear_history():
    conn = get_db_connection()
    conn.execute('DELETE FROM gecmis')
    conn.commit()
    conn.close()
    return jsonify({"success": True})

if __name__ == '__main__':
    # Klasör yoksa oluştur
    if not os.path.exists(app.config['UPLOAD_FOLDER']):
        os.makedirs(app.config['UPLOAD_FOLDER'])
    
    app.run(debug=True, port=5000, threaded=True, use_reloader=False)
