# Outdoor Ekipman E-Ticaretinde İade Yönetimi ve Geri Kazanım Karar Sistemi (B06)

**Öğrenci:** Cihan Özleblebici (251601057)  
**Ders:** BSM2501 Tedarik Zinciri ve Lojistik  

## 1. Proje Amacı
"Likya Outdoor" e-ticaret işletmesi için müşteriden depoya tersine lojistik sürecini izleyen; gelen ürünlerin kusur derecesine (`Kusursuz_A`, `Hafif_Kozmetik_B`, `Onarilabilir_C`, `Agir_Hasar_D`) ve hijyen/güvenlik onayına göre alternatif değerlendirme seçeneklerinin (`STOGA_ALINDI`, `OUTLET_SATIS`, `TEDARIKCI_IADE`, `HURDA_BERTARAF`) Net Gerçekleşebilir Değerini (NRV) hesaplayıp en kârlı kararı öneren masaüstü tabanlı karar destek sistemidir.

## 2. Seçilen Teknolojiler ve Gerekçesi
* **Dil & Arayüz (GUI):** Python & Tkinter (`ttk`) (Modüler yapısı ve ek sunucu kurulumu gerektirmeden 5 sekmeli masaüstü arayüzü sunması nedeniyle seçilmiştir.)
* **Veritabanı:** SQLite (`sqlite3`) (Kurulum gerektirmeden ilişkisel veri bütünlüğü ve kalıcı veri saklama sağladığı için tercih edilmiştir.)
* **Raporlama / Veri Aktarımı:** Python `csv` modülü (Toplu iade içe aktarma ve NRV raporlarını dışa aktarma için kullanılmıştır.)

## 3. Klasör Yapısı
```text
likya-outdoor-returns/
├── main.py             # Uygulamayı başlatan dosya (Giriş ve ana pencere)
├── README.md
├── requirements.txt
├── src/
│   ├── ui/             # Arayüz dosyaları (app.py)
│   ├── services/       # NRV, karar destek ve durum makinesi fonksiyonları
│   └── data/           # Veritabanı bağlantısı, şifre hashleme ve veri erişim katmanı
├── tests/              # Hesaplama fonksiyonları için birim testleri
├── data/               # Sentetik veri seti (CSV/DB) ve veri üretme betiği
├── docs/               # ER diyagramı, wireframe'ler ve 1. hafta kontrol PDF'i
└── excel-kontrol/      # Elle / Excel çapraz kontrol dosyaları
```

## 4. Kullanıcı Rolleri
1. **Admin (`admin`):** Tüm sekmelere, durum geçişlerine, NRV kaydına, CSV içe/dışa aktarmaya ve denetim loglarına tam yetkilidir.
2. **Operasyon (`op_ahmet`):** İade talebini kaydeder, 14 günlük yasal politika kontrolünü yapar, kargoyu depoda teslim alır (`DEPODA_TESLIM`) ve kapanış kararlarını (`STOGA_ALINDI`, `OUTLET_SATIS`, `TEDARIKCI_IADE`, `HURDA_BERTARAF`) uygulayarak otomatik depo stok hareketini tetikler.
3. **Kalite Kontrol (`kalite_veli`):** Depoya ulaşan ürünü muayeneye alır (`KALITE_KONTROL`), kusur derecesini ve hijyen onayını girer, sistemin önerdiği NRV kararını hesaplayıp iadeye kaydeder (kapanış yetkisi yoktur).
4. **Raporlama (`rapor_ayse`):** Salt okunur yetkiye sahiptir; KPI kartlarını, karar kanalı özetini, Pareto analizini, stok hareketlerini ve denetim loglarını izler, NRV simülasyonu yapabilir ve CSV raporu alır.

## 5. Kullanılan Tedarik Zinciri ve Lojistik Kavramları
* **Tersine Lojistik & Durum Makinesi:** İade akışı (`TALEP_ALINDI → DEPODA_TESLIM → KALITE_KONTROL → ONARIM_BEKLIYOR → Kapanış`) sıralı, rol kısıtlı ve geçersiz geçişlere kapalı olarak izlenir.
* **Değerlendirme Kararı (Disposition) ve NRV:** `NRV = Tahmini Satış Fiyatı - Yenileme Maliyeti - Satış Gideri` formülüyle net geri kazanım değeri hesaplanarak en uygun kanal ve hedef raf (`A-01-ANA`, `B-02-OUT`, `D-04-KAR`) önerilir.
* **Kapalı Döngü Tedarik Zinciri:** Kapanış durumlarından birine geçildiğinde ilgili depo lokasyonuna ve stok hareket türüne otomatik kayıt (`stok_hareketleri`) düşülür.
* **İade Oranı ve Pareto Analizi (80/20):** En çok iade gelen ürünler SKU bazında sıralanır ve kümülatif yüzdelerine göre A (%80 Kritik), B (%15 Orta) ve C (%5 Düşük) olarak sınıflandırılır.
* **Denetim İzi (Audit Trail / Log):** Tüm durum geçişleri ve 3. sekmeden kaydedilen NRV kararları tarih-saat, kullanıcı adı ve açıklama bilgisiyle `durum_gecmisi` tablosuna kaydedilir.

## 6. Yapay Zekâ Kullanım Beyanı
Projenin analiz, dokümantasyon ve kod iskeleti oluşturma süreçlerinde Google Gemini aracından yararlanılmıştır. Üretilen tüm veri modelleri ve NRV/Pareto formülleri ders notları ve B06 proje dosyasındaki tanımlarla karşılaştırılarak doğrulanmıştır.