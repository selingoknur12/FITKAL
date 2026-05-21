let model;
const webcamElement = document.getElementById('webcam');
const canvas = document.getElementById('canvas');
const captureBtn = document.getElementById('capture-btn');
const resultArea = document.getElementById('result-area');
const foodNameText = document.getElementById('food-name');
const confidenceText = document.getElementById('confidence-score');
const totalCaloriesText = document.getElementById('total-calories');
const portionSlider = document.getElementById('portion-slider');
const portionLabel = document.getElementById('portion-label');
const saveBtn = document.getElementById('save-btn');
const historyList = document.getElementById('history-list');

let baseCalories = 0;
let currentFoodName = "";

// Yemek Veritabanı (SQL'e benzer mantıkla eşleştirme yapar)
const foodDatabase = {
    'pizza': { ad: 'Pizza', kalori: 266 },
    'cheeseburger': { ad: 'Çizburger', kalori: 263 },
    'hamburger': { ad: 'Hamburger', kalori: 250 },
    'hotdog': { ad: 'Sosisli Sandviç', kalori: 290 },
    'banana': { ad: 'Muz', kalori: 89 },
    'apple': { ad: 'Elma', kalori: 52 },
    'orange': { ad: 'Portakal', kalori: 47 },
    'broccoli': { ad: 'Brokoli', kalori: 34 },
    'ice cream': { ad: 'Dondurma', kalori: 207 },
    'egg': { ad: 'Yumurta', kalori: 155 },
    'carbonara': { ad: 'Makarna', kalori: 350 },
    'sandwich': { ad: 'Sandviç', kalori: 240 }
};

// 1. Yapay Zekayı ve Kamerayı Başlat
async function init() {
    console.log('Model yükleniyor...');
    model = await mobilenet.load();
    console.log('Model yüklendi.');
    document.getElementById('loading-overlay').classList.add('d-none');

    try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true });
        webcamElement.srcObject = stream;
    } catch (err) {
        alert('Kameraya erişilemedi! Lütfen izin verin.');
    }
    
    loadHistory();
}

// 2. Fotoğraf Çek ve Analiz Et
captureBtn.onclick = async () => {
    // Fotoğrafı yakala
    canvas.width = webcamElement.videoWidth;
    canvas.height = webcamElement.videoHeight;
    canvas.getContext('2d').drawImage(webcamElement, 0, 0);
    
    // Analiz yap
    const predictions = await model.classify(canvas);
    console.log(predictions);

    const topResult = predictions[0];
    const detectedName = topResult.className.toLowerCase();
    
    // Veritabanımızda ara
    let found = false;
    for (let key in foodDatabase) {
        if (detectedName.includes(key)) {
            currentFoodName = foodDatabase[key].ad;
            baseCalories = foodDatabase[key].kalori;
            found = true;
            break;
        }
    }

    if (!found) {
        currentFoodName = detectedName.split(',')[0];
        baseCalories = 150; // Bilinmeyenler için ortalama
    }

    // Sonuçları göster
    foodNameText.innerText = currentFoodName;
    confidenceText.innerText = `Güven Oranı: %${(topResult.probability * 100).toFixed(1)}`;
    updateCalories();
    
    resultArea.classList.remove('d-none');
    window.scrollTo(0, document.body.scrollHeight);
};

// 3. Porsiyon Güncelleme
portionSlider.oninput = updateCalories;

function updateCalories() {
    const portion = parseFloat(portionSlider.value);
    portionLabel.innerText = portion.toFixed(1);
    totalCaloriesText.innerText = Math.round(baseCalories * portion);
}

// 4. SQL Veritabanına Kaydet (Node.js API çağrısı)
saveBtn.onclick = async () => {
    const portion = parseFloat(portionSlider.value);
    const total = Math.round(baseCalories * portion);

    try {
        const response = await fetch('http://localhost:3000/api/kaydet', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({
                yemek_ad: currentFoodName,
                kalori: total,
                porsiyon: portion
            })
        });

        if (response.ok) {
            alert('SQL Veritabanına Başarıyla Kaydedildi!');
            loadHistory();
        }
    } catch (err) {
        alert('Sunucuya bağlanılamadı! Lütfen Node.js sunucusunun çalıştığından emin olun.');
    }
};

// 5. SQL'den Geçmişi Getir
async function loadHistory() {
    try {
        const response = await fetch('http://localhost:3000/api/gecmis');
        const data = await response.json();
        
        historyList.innerHTML = '';
        let totalDaily = 0;

        data.forEach(item => {
            totalDaily += item.kalori;
            const li = document.createElement('div');
            li.className = 'list-group-item d-flex justify-content-between align-items-center animate__animated animate__fadeIn';
            li.innerHTML = `
                <div>
                    <h6 class="mb-0 fw-bold">${item.yemek_ad}</h6>
                    <small class="text-muted">${item.porsiyon} Porsiyon</small>
                </div>
                <span class="badge bg-success rounded-pill">${item.kalori} kcal</span>
            `;
            historyList.appendChild(li);
        });

        document.getElementById('daily-total').innerText = totalDaily;
        const progress = Math.min((totalDaily / 2000) * 100, 100);
        document.getElementById('daily-progress').style.width = `${progress}%`;

    } catch (err) {
        console.log('Geçmiş yüklenemedi.');
    }
}

init();
