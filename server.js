const express = require('express');
const sqlite3 = require('sqlite3').verbose();
const cors = require('cors');
const path = require('path');

const app = express();
app.use(express.json());
app.use(cors());
app.use(express.static('public'));

// SQL Veritabanına Bağlan (SQLite)
const db = new sqlite3.Database('./fitkal.db', (err) => {
    if (err) console.error('Veritabanı hatası:', err.message);
    console.log('FitKal SQL Veritabanına bağlanıldı.');
});

// Tabloyu Oluştur (SQL Sorgusu)
db.serialize(() => {
    db.run(`CREATE TABLE IF NOT EXISTS tuketim (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        yemek_ad TEXT NOT NULL,
        kalori INTEGER NOT NULL,
        porsiyon REAL NOT NULL,
        tarih TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )`);
});

// Yeni Kayıt Ekle (INSERT INTO - SQL)
app.post('/api/kaydet', (req) => {
    const { yemek_ad, kalori, porsiyon } = req.body;
    const sql = `INSERT INTO tuketim (yemek_ad, kalori, porsiyon) VALUES (?, ?, ?)`;
    
    db.run(sql, [yemek_ad, kalori, porsiyon], function(err) {
        if (err) return console.error(err.message);
        console.log(`${yemek_ad} kaydedildi. ID: ${this.lastID}`);
    });
});

// Geçmişi Getir (SELECT * FROM - SQL)
app.get('/api/gecmis', (req, res) => {
    const sql = `SELECT * FROM tuketim ORDER BY tarih DESC LIMIT 10`;
    db.all(sql, [], (err, rows) => {
        if (err) throw err;
        res.json(rows);
    });
});

const PORT = 3000;
app.listen(PORT, () => {
    console.log(`FitKal Sunucusu çalışıyor: http://localhost:${PORT}`);
});
