# İkinciTur — Outdoor Ekipman E-Ticaretinde İade Yönetimi ve Geri Kazanım Karar Sistemi (B06)

**Öğrenci:** Cihan Özleblebici (251601057)  
**Ders:** BSM2501 Tedarik Zinciri ve Lojistik  

## 1. Proje Amacı
"Likya Outdoor" e-ticaret işletmesi için müşteriden depoya tersine lojistik sürecini izleyen; gelen ürünlerin muayene durum sınıfına (A, B, C, D) ve sezon değer kaybına göre alternatif değerlendirme seçeneklerinin (yeniden satış, outlet, tedarikçiye iade, geri dönüşüm, bağış/imha) Net Geri Kazanım Değerini (NRV) hesaplayıp en kârlı kararı öneren web tabanlı karar destek sistemidir.

## 2. Seçilen Teknolojiler ve Gerekçesi
* **Backend:** Python & Flask (Hafif yapısı ve modüler servis katmanı kurulumuna uygunluğu nedeniyle seçilmiştir.)
* **Veritabanı:** SQLite & Flask-SQLAlchemy (Kurulum gerektirmeden ilişkisel veri bütünlüğü ve kalıcı veri saklama sağladığı için tercih edilmiştir.)
* **Frontend:** HTML5, CSS3, Jinja2 ve Chart.js

## 3. Klasör Yapısı
```text
likya-outdoor-returns/
├── README.md
├── requirements.txt
├── src/
│   ├── ui/             # Arayüz şablonları ve statik dosyalar
│   ├── services/       # NRV, Pareto, çevrim süresi ve karar destek fonksiyonları
│   └── data/           # Veritabanı modelleri ve veri erişim katmanı
├── tests/              # Hesaplama fonksiyonları için birim testleri
├── data/               # Sentetik veri seti (CSV/SQL) ve veri üretme betiği
├── docs/               # ER diyagramı, wireframe'ler ve 1. hafta kontrol PDF'i
└── excel-kontrol/      # Elle / Excel çapraz kontrol dosyaları
```
## 4. Kullanıcı Rolleri
1. **Müşteri Hizmetleri:** İade talebini kaydeder, 14 gün ve ürün türü politikasına göre onay/ret verir, para iadesini tamamlar.
2. **İade Muayene Personeli:** Depoya ulaşan koliyi kabul eder, durum sınıfını (A, B, C, D) ve bulguları girer, sistemin önerdiği değerlendirme kararını onaylar veya gerekçeyle değiştirir.
3. **Yönetici:** İndirim oranları, yenileme maliyetleri ve sezonluk değer kaybı parametrelerini günceller; KPI ve raporları izler.

## 5. Kullanılan Tedarik Zinciri ve Lojistik Kavramları
* **Tersine Lojistik & Durum Makinesi:** İade akışı (`Talep → Onay → Kabul → Muayene → Karar → Kapanış`) sıralı ve geri atlamasız izlenir, aşama süreleri ölçülür.
* **Değerlendirme Kararı (Disposition) ve NRV:** 5 alternatif seçeneğin Net Geri Kazanım Değeri (NRV) hesaplanarak en yüksek getiriyi sağlayan seçenek önerilir.
* **Sezon Değer Kaybı:** Sezonluk ürünlerde (çadır, uyku tulumu) sezon sonuna kalan haftaya göre haftalık değer kaybı uygulanır.
* **Kapalı Döngü Tedarik Zinciri:** Yeniden satış ve outlet kararları ilgili stok kategorilerine otomatik geri eklenir.
* **İade Oranı ve Pareto Analizi:** Ürün/kategori bazında iade oranları ve iade nedenlerinin kümülatif Pareto dağılımı hesaplanır.
* **İade Maliyeti ve Çevrim Süresi:** Ters kargo, işçilik, yenileme ve değer kaybı kalemlerinden birim iade maliyeti ile aşama bazlı çevrim süreleri hesaplanır.

## 6. Yapay Zekâ Kullanım Beyanı
Projenin analiz, dokümantasyon ve kod iskeleti oluşturma süreçlerinde Google Gemini aracından yararlanılmıştır. Üretilen tüm veri modelleri ve NRV/Pareto formülleri ders notları ve B06 proje dosyasındaki tanımlarla karşılaştırılarak doğrulanmıştır.
