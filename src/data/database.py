import sqlite3
from pathlib import Path
import hashlib

VERITABANI_YOLU = Path(__file__).resolve().parents[2] / "data" / "ikincitur.db"

def sifre_hashle(sifre: str) -> str:
    return hashlib.sha256(sifre.encode("utf-8")).hexdigest()

def baglanti_al(veritabani_yolu: Path = VERITABANI_YOLU) -> sqlite3.Connection:
    veritabani_yolu.parent.mkdir(parents=True, exist_ok=True)
    baglanti = sqlite3.connect(str(veritabani_yolu))
    baglanti.row_factory = sqlite3.Row
    baglanti.execute("PRAGMA foreign_keys = ON;")
    return baglanti


def veritabani_kur(veritabani_yolu: Path = VERITABANI_YOLU) -> None:
    baglanti = baglanti_al(veritabani_yolu)
    imlec = baglanti.cursor()

    imlec.executescript(
        """
   -- 1. Kullanıcılar ve Roller
        CREATE TABLE IF NOT EXISTS kullanicilar (
            kullanici_id INTEGER PRIMARY KEY AUTOINCREMENT,
            kullanici_adi TEXT UNIQUE NOT NULL,
            sifre_hash TEXT NOT NULL,
            ad_soyad TEXT NOT NULL,
            rol TEXT NOT NULL CHECK(rol IN ('Admin', 'Operasyon', 'Kalite_Kontrol', 'Raporlama'))
        );

        -- 2. Tedarikçiler
        CREATE TABLE IF NOT EXISTS tedarikciler (
            tedarikci_id INTEGER PRIMARY KEY AUTOINCREMENT,
            tedarikci_adi TEXT NOT NULL,
            kategori_uzmanligi TEXT NOT NULL,
            ortalama_tedarik_gun INTEGER DEFAULT 7
        );

        -- 3. Ürün Kataloğu (SKU)
        CREATE TABLE IF NOT EXISTS urunler (
            sku TEXT PRIMARY KEY,
            urun_adi TEXT NOT NULL,
            kategori TEXT NOT NULL CHECK(kategori IN ('Kamp', 'Tirmanis', 'Doga_Yuruyusu', 'Su_Sporlari')),
            liste_fiyati REAL NOT NULL CHECK(liste_fiyati > 0),
            birim_maliyet REAL NOT NULL CHECK(birim_maliyet >= 0),
            tedarikci_id INTEGER,
            FOREIGN KEY (tedarikci_id) REFERENCES tedarikciler(tedarikci_id)
        );

        -- 4. Müşteri Siparişleri
        CREATE TABLE IF NOT EXISTS siparisler (
            siparis_id TEXT PRIMARY KEY,
            musteri_adi TEXT NOT NULL,
            satis_kanali TEXT NOT NULL CHECK(satis_kanali IN ('Web', 'Pazaryeri', 'Magaza')),
            siparis_tarihi TEXT NOT NULL,
            sku TEXT NOT NULL,
            adet INTEGER NOT NULL CHECK(adet > 0),
            birim_satis_fiyati REAL NOT NULL,
            FOREIGN KEY (sku) REFERENCES urunler(sku)
        );

        -- 5. İade Talepleri (Ana Operasyon Tablosu)
        CREATE TABLE IF NOT EXISTS iade_talepleri (
            iade_id TEXT PRIMARY KEY,
            siparis_id TEXT NOT NULL,
            sku TEXT NOT NULL,
            iade_tarihi TEXT NOT NULL,
            iade_nedeni TEXT NOT NULL CHECK(iade_nedeni IN ('Beden_Uyumsuzlugu', 'Uretim_Hatasi', 'Kargo_Hasari', 'Vazgecme', 'Eksik_Parca')),
            mevcut_durum TEXT NOT NULL CHECK(mevcut_durum IN ('TALEP_ALINDI', 'DEPODA_TESLIM', 'KALITE_KONTROL', 'ONARIM_BEKLIYOR', 'STOGA_ALINDI', 'OUTLET_SATIS', 'TEDARIKCI_IADE', 'HURDA_BERTARAF')),
            tahmini_satis_fiyati REAL DEFAULT 0,
            yenileme_maliyeti REAL DEFAULT 0,
            satis_gideri REAL DEFAULT 0,
            nrv_degeri REAL DEFAULT 0,
            karar_onerisi TEXT DEFAULT 'BEKLEMEDE',
            sorumlu_kullanici TEXT,
            FOREIGN KEY (siparis_id) REFERENCES siparisler(siparis_id),
            FOREIGN KEY (sku) REFERENCES urunler(sku)
        );

        -- 6. Kalite Kontrol ve Kusur Derecelendirme
        CREATE TABLE IF NOT EXISTS kalite_kontrolleri (
            kontrol_id INTEGER PRIMARY KEY AUTOINCREMENT,
            iade_id TEXT NOT NULL,
            kontrol_tarihi TEXT NOT NULL,
            kusur_derecesi TEXT NOT NULL CHECK(kusur_derecesi IN ('Kusursuz_A', 'Hafif_Kozmetik_B', 'Onarilabilir_C', 'Agir_Hasar_D')),
            hijyen_uygun_mu INTEGER NOT NULL CHECK(hijyen_uygun_mu IN (0, 1)),
            aciklama TEXT,
            FOREIGN KEY (iade_id) REFERENCES iade_talepleri(iade_id)
        );

        -- 7. Yenileme / Tamir İşlemleri
        CREATE TABLE IF NOT EXISTS yenileme_islemleri (
            islem_id INTEGER PRIMARY KEY AUTOINCREMENT,
            iade_id TEXT NOT NULL,
            islem_turu TEXT NOT NULL,
            malzeme_maliyeti REAL NOT NULL DEFAULT 0,
            iscilik_maliyeti REAL NOT NULL DEFAULT 0,
            tamamlanma_tarihi TEXT,
            FOREIGN KEY (iade_id) REFERENCES iade_talepleri(iade_id)
        );

        -- 8. Stok Lokasyonları (Depo Raf & Bölge)
        CREATE TABLE IF NOT EXISTS stok_lokasyonlari (
            lokasyon_kodu TEXT PRIMARY KEY,
            depo_bolgesi TEXT NOT NULL,
            raf_no TEXT NOT NULL,
            kapasite INTEGER NOT NULL
        );

        -- 9. Stok Hareketleri (Geri Kazanım Girişleri)
        CREATE TABLE IF NOT EXISTS stok_hareketleri (
            hareket_id INTEGER PRIMARY KEY AUTOINCREMENT,
            iade_id TEXT NOT NULL,
            sku TEXT NOT NULL,
            lokasyon_kodu TEXT NOT NULL,
            hareket_turu TEXT NOT NULL CHECK(hareket_turu IN ('BIRINCIL_STOK', 'OUTLET_STOK', 'HURDA_CIKIS', 'TEDARIKCI_CIKIS')),
            miktar INTEGER NOT NULL DEFAULT 1,
            hareket_tarihi TEXT NOT NULL,
            FOREIGN KEY (iade_id) REFERENCES iade_talepleri(iade_id),
            FOREIGN KEY (sku) REFERENCES urunler(sku),
            FOREIGN KEY (lokasyon_kodu) REFERENCES stok_lokasyonlari(lokasyon_kodu)
        );

        -- 10. Durum Geçmişi ve Denetim İzi (Audit Log)
        CREATE TABLE IF NOT EXISTS durum_gecmisi (
            log_id INTEGER PRIMARY KEY AUTOINCREMENT,
            iade_id TEXT NOT NULL,
            onceki_durum TEXT,
            yeni_durum TEXT NOT NULL,
            degistiren_kullanici TEXT NOT NULL,
            islem_zamani TEXT NOT NULL,
            notlar TEXT,
            FOREIGN KEY (iade_id) REFERENCES iade_talepleri(iade_id)
        );
        """
    )

    # Varsayılan kullanıcılar ve depo lokasyonları
    imlec.executemany(
        "INSERT OR IGNORE INTO kullanicilar (kullanici_adi, sifre_hash, ad_soyad, rol) VALUES (?, ?, ?, ?)",
        [
            ("admin", sifre_hashle("1234"), "Sistem Yöneticisi", "Admin"),
            ("op_ahmet", sifre_hashle("1234"), "Ahmet Yılmaz (Depo)", "Operasyon"),
            ("kalite_veli", sifre_hashle("1234"), "Veli Demir (Kalite Kontrol)", "Kalite_Kontrol"),
            ("rapor_ayse", sifre_hashle("1234"), "Ayşe Demir (Finans & Analiz)", "Raporlama"),
        ],
    )

    imlec.executemany(
        "INSERT OR IGNORE INTO stok_lokasyonlari (lokasyon_kodu, depo_bolgesi, raf_no, kapasite) VALUES (?, ?, ?, ?)",
        [
            ("A-01-ANA", "Birincil Satış Deposu", "Raf A1", 500),
            ("B-02-OUT", "Outlet & İkinci El Reyonu", "Raf B2", 300),
            ("C-03-TAM", "Atölye & Yenileme Alanı", "Tezgah C3", 100),
            ("D-04-KAR", "Karantina & Hurda Bölgesi", "Kafes D4", 200),
        ],
    )

    baglanti.commit()
    baglanti.close()


if __name__ == "__main__":
    veritabani_kur()
    print(f"Veritabanı başarıyla oluşturuldu: {VERITABANI_YOLU}")