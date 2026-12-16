"""
MODÜL: Çekirdek İş Kuralları Birim Testleri
AMAÇ: NRV formülü, karar motoru ve durum makinesi kısıtlarını doğrular.
"""

import tempfile
import unittest
from pathlib import Path
from src.data.database import baglanti_al, veritabani_kur
from src.services.nrv_engine import aksiyon_karari_ver, nrv_hesapla
from src.services.state_machine import GecersizDurumGecisiHatasi, durum_guncelle


class CekirdekTestleri(unittest.TestCase):
    def setUp(self):
        f = tempfile.NamedTemporaryFile(delete=False, suffix=".db")
        f.close()
        self.db = Path(f.name)
        veritabani_kur(self.db)
        c = baglanti_al(self.db)
        c.execute("INSERT INTO tedarikciler VALUES (1, 'Test', 'Kamp', 5)")
        c.execute("INSERT INTO urunler VALUES ('SKU-1', 'Çadır', 'Kamp', 5000, 2500, 1)")
        c.execute("INSERT INTO siparisler VALUES ('SIP-1', 'Ali', 'Web', '2026-10-01', 'SKU-1', 1, 5000)")
        c.execute("INSERT INTO iade_talepleri (iade_id, siparis_id, sku, iade_tarihi, iade_nedeni, mevcut_durum) VALUES ('IAD-1', 'SIP-1', 'SKU-1', '2026-10-05', 'Vazgecme', 'TALEP_ALINDI')")
        c.commit()
        c.close()

    def tearDown(self):
        self.db.unlink(missing_ok=True)

    def test_kurallar(self):
        self.assertEqual(nrv_hesapla(4000, 300, 200), 3500.0)
        self.assertEqual(aksiyon_karari_ver("Kusursuz_A", False, "Vazgecme", 5000, 2500, 4500, 100, 200)["karar"], "HURDA_BERTARAF")
        self.assertEqual(aksiyon_karari_ver("Onarilabilir_C", True, "Kargo_Hasari", 5000, 2500, 1000, 900, 250)["karar"], "HURDA_BERTARAF")
        self.assertEqual(aksiyon_karari_ver("Kusursuz_A", True, "Beden_Uyumsuzlugu", 5000, 2500, 4600, 100, 300)["karar"], "STOGA_ALINDI")
        self.assertTrue(durum_guncelle("IAD-1", "DEPODA_TESLIM", "op_ahmet", "Teslim", self.db)[0])
        with self.assertRaises(GecersizDurumGecisiHatasi):
            durum_guncelle("IAD-1", "STOGA_ALINDI", "op_ahmet", "Hatalı geçiş", self.db)


if __name__ == "__main__":
    unittest.main()