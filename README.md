# Outdoor Ekipman E-Ticaretinde İade Yönetimi ve Geri Kazanım Sistemi (B06)

**Öğrenci:** Cihan Özleblebici (251601057)  
**Ders:** BSM2501 Tedarik Zinciri ve Lojistik  

## 1. Proje Amacı
Likya Outdoor için iade edilen ürünleri takip eden, kusur durumuna göre **NRV** (Net Gerçekleşebilir Değer) hesaplayıp en kârlı geri kazanım kararını (Stok, Outlet, Tedarikçi İade, Hurda) öneren masaüstü karar destek sistemidir.

## 2. Teknolojiler
* **Dil & Arayüz:** Python ve Tkinter
* **Veritabanı:** SQLite
* **Raporlama:** CSV içe/dışa aktarma

## 3. Klasör Yapısı
```text
likya-outdoor-returns/
├── main.py             # Uygulamayı başlatan dosya
├── README.md
├── requirements.txt
├── src/
│   ├── ui/             # Arayüz dosyaları (app.py)
│   ├── services/       # NRV ve durum makinesi kodları
│   └── data/           # Veritabanı bağlantısı (database.py)
├── data/               # Sentetik veri seti ve üretme betiği
└── docs/               # Diyagramlar ve proje belgeleri
```

## 4. Kullanıcı Rolleri
* **Admin:** Tüm yetkilere sahiptir.
* **Operasyon:** İade kaydı açar, kargoyu teslim alır ve kapanış kararı verir (stok hareketi otomatik oluşur).
* **Kalite Kontrol:** Ürünü inceler, kusur derecesi ve NRV değerini kaydeder.
* **Raporlama:** Sadece verileri görüntüler ve CSV raporu alır (değişiklik yapamaz).

## 5. Temel Özellikler
* **Durum Takibi:** İade süreci adım adım ve kurallı ilerler (`Talep → Teslim → Kontrol → Kapanış`).
* **NRV Hesabı:** `Tahmini Satış - Yenileme Maliyeti - Satış Gideri` formülüyle en uygun satış kanalı önerilir.
* **Otomatik Stok Hareketi:** Kapanış yapıldığında ürün ilgili rafa otomatik olarak işlenir.
* **Pareto Analizi (80/20):** En çok iade gelen ürünler A, B, C olarak sınıflandırılır.
* **Denetim Logları:** Tüm durum değişiklikleri ve NRV kayıtları tarih ve kullanıcıyla kaydedilir.

## 6. Yapay Zekâ Kullanım Beyanı
Projenin analiz, dokümantasyon ve kod iskeleti oluşturma süreçlerinde Google Gemini aracından yararlanılmıştır. Üretilen tüm veri modelleri ve NRV/Pareto formülleri ders notları ve B06 proje dosyasındaki tanımlarla karşılaştırılarak doğrulanmıştır.