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
