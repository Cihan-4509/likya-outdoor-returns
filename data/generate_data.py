"""
MODÜL: Sentetik Operasyonel Veri Seti Üreticisi
AMAÇ: Likya Outdoor mağazası için 4 tedarikçi, 12 outdoor SKU, 60 müşteri siparişi,
      35 iade talebi, kalite kontrol puanları, tamir kayıtları ve denetim izi loglarını
      ilişkisel bütünlük kurallarına uygun biçimde otomatik üretir.
"""

import random
from datetime import datetime, timedelta
from pathlib import Path
from src.data.database import baglanti_al, veritabani_kur, VERITABANI_YOLU
from src.services.nrv_engine import aksiyon_karari_ver


def sentetik_veri_uret(veritabani_yolu: Path = VERITABANI_YOLU) -> None:
    veritabani_kur(veritabani_yolu)
    baglanti = baglanti_al(veritabani_yolu)
    imlec = baglanti.cursor()

    imlec.execute("SELECT COUNT(*) as sayi FROM urunler")
    if imlec.fetchone()["sayi"] > 0:
        baglanti.close()
        return

    random.seed(42)

    tedarikciler = [
        ("Alpinist Kamp Ekipmanları A.Ş.", "Kamp", 5),
        ("KayaTırmanış Teknik Ltd.", "Tirmanis", 10),
        ("Likya Trekking & Ayakkabı San.", "Doga_Yuruyusu", 7),
        ("MaviKoy Su Sporları İth.", "Su_Sporlari", 12),
    ]
    imlec.executemany(
        "INSERT INTO tedarikciler (tedarikci_adi, kategori_uzmanligi, ortalama_tedarik_gun) VALUES (?, ?, ?)",
        tedarikciler,
    )

    urunler = [
        ("LKY-KMP-001", "Likya 4 Mevsim Dağcı Çadırı (2 Kişilik)", "Kamp", 6400.0, 3200.0, 1),
        ("LKY-KMP-002", "Kaz Tüyü Uyku Tulumu (-10°C)", "Kamp", 4800.0, 2300.0, 1),
        ("LKY-KMP-003", "Ultra Hafif Titanyum Kamp Ocağı", "Kamp", 1650.0, 750.0, 1),
        ("LKY-TRM-001", "Dinamik Tırmanış İpi 60m (9.8mm)", "Tirmanis", 5200.0, 2600.0, 2),
        ("LKY-TRM-002", "Karbon Kask ve Emniyet Kemeri Seti", "Tirmanis", 3900.0, 1850.0, 2),
        ("LKY-TRM-003", "Vidalı Alüminyum Karabina Seti (6'lı)", "Tirmanis", 1450.0, 620.0, 2),
        ("LKY-YRY-001", "Gore-Tex Su Geçirmez Trekking Botu", "Doga_Yuruyusu", 4500.0, 2100.0, 3),
        ("LKY-YRY-002", "65L Ergonomik Sırt Çantası", "Doga_Yuruyusu", 3600.0, 1700.0, 3),
        ("LKY-YRY-003", "Karbon Fiber Teleskopik Baton Çifti", "Doga_Yuruyusu", 1500.0, 680.0, 3),
        ("LKY-SUS-001", "Şişme Touring SUP Kürek Sörfü Seti", "Su_Sporlari", 12500.0, 6400.0, 4),
        ("LKY-SUS-002", "3mm Neopren Tam Boy Dalış Elbisesi", "Su_Sporlari", 3800.0, 1750.0, 4),
        ("LKY-SUS-003", "Su Geçirmez 30L Dry-Bag Çanta", "Su_Sporlari", 950.0, 380.0, 4),
    ]
    imlec.executemany(
        "INSERT INTO urunler (sku, urun_adi, kategori, liste_fiyati, birim_maliyet, tedarikci_id) VALUES (?, ?, ?, ?, ?, ?)",
        urunler,
    )

    musteriler = [
        "Burak Kaya", "Selin Arslan", "Emre Çelik", "Zeynep Koç", "Mert Aydın",
        "Elif Şahin", "Caner Yıldız", "Deniz Öztürk", "Gökhan Aksoy", "İrem Polat",
        "Kerem Erdoğan", "Melis Yavuz", "Oğuzhan Kurt", "Seda Özkan", "Tolga Aydın",
    ]
    kanallar = ["Web", "Pazaryeri", "Magaza"]
    baslangic_tarihi = datetime(2026, 9, 1)

    siparisler = []
    for i in range(1, 61):
        siparis_id = f"SIP-2026-{i:04d}"
        urun = random.choice(urunler)
        siparis_tarihi = (baslangic_tarihi + timedelta(days=random.randint(0, 75))).strftime("%Y-%m-%d")
        siparisler.append((
            siparis_id,
            random.choice(musteriler),
            random.choice(kanallar),
            siparis_tarihi,
            urun[0],
            random.randint(1, 2),
            urun[3],
        ))

    imlec.executemany(
        "INSERT INTO siparisler (siparis_id, musteri_adi, satis_kanali, siparis_tarihi, sku, adet, birim_satis_fiyati) VALUES (?, ?, ?, ?, ?, ?, ?)",
        siparisler,
    )

    nedenler = ["Beden_Uyumsuzlugu", "Uretim_Hatasi", "Kargo_Hasari", "Vazgecme", "Eksik_Parca"]
    kusurlar = ["Kusursuz_A", "Hafif_Kozmetik_B", "Onarilabilir_C", "Agir_Hasar_D"]
    secilen_siparisler = random.sample(siparisler, 35)

    for idx, siparis in enumerate(secilen_siparisler, start=1):
        iade_id = f"IAD-2026-{idx:03d}"
        siparis_id = siparis[0]
        sku = siparis[4]
        urun_bilgi = next(u for u in urunler if u[0] == sku)
        liste_fiyati, birim_maliyet = urun_bilgi[3], urun_bilgi[4]

        sip_dt = datetime.strptime(siparis[3], "%Y-%m-%d")
        iade_tarihi = (sip_dt + timedelta(days=random.randint(2, 14))).strftime("%Y-%m-%d")
        neden = random.choice(nedenler)
        kusur = random.choices(kusurlar, weights=[40, 30, 20, 10])[0]
        hijyen = 0 if (sku in ("LKY-SUS-002", "LKY-KMP-002") and random.random() < 0.25) else 1

        if kusur == "Kusursuz_A":
            tahmini_satis = round(liste_fiyati * 0.95, 2)
            yenileme = round(liste_fiyati * 0.02, 2)
        elif kusur == "Hafif_Kozmetik_B":
            tahmini_satis = round(liste_fiyati * 0.72, 2)
            yenileme = round(liste_fiyati * 0.05, 2)
        elif kusur == "Onarilabilir_C":
            tahmini_satis = round(liste_fiyati * 0.60, 2)
            yenileme = round(liste_fiyati * 0.18, 2)
        else:
            tahmini_satis = round(liste_fiyati * 0.15, 2)
            yenileme = round(liste_fiyati * 0.35, 2)

        satis_gideri = round(tahmini_satis * 0.12 + 45.0, 2)
        sonuc = aksiyon_karari_ver(
            kusur, bool(hijyen), neden, liste_fiyati, birim_maliyet, tahmini_satis, yenileme, satis_gideri
        )

        if idx <= 25:
            mevcut_durum = sonuc["karar"]
        elif idx <= 30:
            mevcut_durum = "KALITE_KONTROL"
        else:
            mevcut_durum = "DEPODA_TESLIM"

        imlec.execute(
            """
            INSERT INTO iade_talepleri (
                iade_id, siparis_id, sku, iade_tarihi, iade_nedeni, mevcut_durum,
                tahmini_satis_fiyati, yenileme_maliyeti, satis_gideri, nrv_degeri, karar_onerisi, sorumlu_kullanici
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                iade_id, siparis_id, sku, iade_tarihi, neden, mevcut_durum,
                tahmini_satis, yenileme, satis_gideri, sonuc["nrv"], sonuc["karar"], "op_ahmet"
            ),
        )

        imlec.execute(
            """
            INSERT INTO kalite_kontrolleri (iade_id, kontrol_tarihi, kusur_derecesi, hijyen_uygun_mu, aciklama)
            VALUES (?, ?, ?, ?, ?)
            """,
            (iade_id, iade_tarihi, kusur, hijyen, sonuc["gerekce"]),
        )

        if kusur == "Onarilabilir_C":
            imlec.execute(
                """
                INSERT INTO yenileme_islemleri (iade_id, islem_turu, malzeme_maliyeti, iscilik_maliyeti, tamamlanma_tarihi)
                VALUES (?, ?, ?, ?, ?)
                """,
                (iade_id, "Dikiş/Fermuar Yenileme ve Su İtici Kaplama", round(yenileme * 0.4, 2), round(yenileme * 0.6, 2), iade_tarihi),
            )

        if idx <= 25:
            hareket_tipi = {
                "STOGA_ALINDI": "BIRINCIL_STOK",
                "OUTLET_SATIS": "OUTLET_STOK",
                "TEDARIKCI_IADE": "TEDARIKCI_CIKIS",
                "HURDA_BERTARAF": "HURDA_CIKIS",
            }[mevcut_durum]
            imlec.execute(
                """
                INSERT INTO stok_hareketleri (iade_id, sku, lokasyon_kodu, hareket_turu, miktar, hareket_tarihi)
                VALUES (?, ?, ?, ?, 1, ?)
                """,
                (iade_id, sku, sonuc["hedef_lokasyon"], hareket_tipi, iade_tarihi),
            )

        imlec.execute(
            """
            INSERT INTO durum_gecmisi (iade_id, onceki_durum, yeni_durum, degistiren_kullanici, islem_zamani, notlar)
            VALUES (?, 'TALEP_ALINDI', ?, 'op_ahmet', ?, ?)
            """,
            (iade_id, mevcut_durum, f"{iade_tarihi} 14:30:00", sonuc["gerekce"]),
        )

    baglanti.commit()
    baglanti.close()


if __name__ == "__main__":
    sentetik_veri_uret()
    print("60 sipariş ve 35 iade kaydı başarıyla oluşturuldu.")