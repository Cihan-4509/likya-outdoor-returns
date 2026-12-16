"""
MODÜL: Durum Geçiş Makinesi ve Denetim İzi (State Machine & Audit Log)
AMAÇ: İade taleplerinin yalnızca izin verilen iş akışı sırasıyla ilerlemesini sağlar
      (örneğin Kalite Kontrol yapılmadan doğrudan Stoğa Alınma gibi kural ihlallerini engeller)
      ve yapılan her durum değişikliğini zaman damgasıyla 'durum_gecmisi' tablosuna kaydeder.
"""

from datetime import datetime
from pathlib import Path
from src.data.database import baglanti_al, VERITABANI_YOLU

GECERLI_GECISLER = {
    "TALEP_ALINDI": ["DEPODA_TESLIM"],
    "DEPODA_TESLIM": ["KALITE_KONTROL"],
    "KALITE_KONTROL": ["ONARIM_BEKLIYOR", "STOGA_ALINDI", "OUTLET_SATIS", "TEDARIKCI_IADE", "HURDA_BERTARAF"],
    "ONARIM_BEKLIYOR": ["STOGA_ALINDI", "OUTLET_SATIS", "HURDA_BERTARAF"],
    "STOGA_ALINDI": [],
    "OUTLET_SATIS": [],
    "TEDARIKCI_IADE": [],
    "HURDA_BERTARAF": [],
}

DURUM_ETIKETLERI = {
    "TALEP_ALINDI": "1. Talep Alındı",
    "DEPODA_TESLIM": "2. Depoda Teslim",
    "KALITE_KONTROL": "3. Kalite Kontrol",
    "ONARIM_BEKLIYOR": "4. Onarım Bekliyor",
    "STOGA_ALINDI": "5A. Birincil Stoğa Alındı",
    "OUTLET_SATIS": "5B. Outlet Satışa Ayrıldı",
    "TEDARIKCI_IADE": "5C. Tedarikçiye İade Edildi",
    "HURDA_BERTARAF": "5D. Hurda / Bertaraf",
}


class GecersizDurumGecisiHatasi(ValueError):
    """Kural dışı durum geçişi yapılmaya çalışıldığında fırlatılır."""


def gecis_gecerli_mi(mevcut_durum: str, hedef_durum: str) -> bool:
    return hedef_durum in GECERLI_GECISLER.get(mevcut_durum, [])


def durum_guncelle(
    iade_id: str,
    hedef_durum: str,
    kullanici_adi: str,
    notlar: str = "",
    veritabani_yolu: Path = VERITABANI_YOLU,
) -> tuple[bool, str]:
    baglanti = baglanti_al(veritabani_yolu)
    imlec = baglanti.cursor()

    imlec.execute("SELECT mevcut_durum FROM iade_talepleri WHERE iade_id = ?", (iade_id,))
    kayit = imlec.fetchone()
    if not kayit:
        baglanti.close()
        raise ValueError(f"İade kaydı bulunamadı: {iade_id}")

    mevcut_durum = kayit["mevcut_durum"]
    if not gecis_gecerli_mi(mevcut_durum, hedef_durum):
        baglanti.close()
        izinliler = ", ".join(GECERLI_GECISLER.get(mevcut_durum, [])) or "YOK (Nihai Durum)"
        raise GecersizDurumGecisiHatasi(
            f"Kural İhlali: '{mevcut_durum}' durumundan doğrudan '{hedef_durum}' durumuna geçilemez. "
            f"İzin verilen sonraki durumlar: [{izinliler}]"
        )

    simdi = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    imlec.execute(
        "UPDATE iade_talepleri SET mevcut_durum = ?, sorumlu_kullanici = ? WHERE iade_id = ?",
        (hedef_durum, kullanici_adi, iade_id),
    )
    imlec.execute(
        """
        INSERT INTO durum_gecmisi (iade_id, onceki_durum, yeni_durum, degistiren_kullanici, islem_zamani, notlar)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (iade_id, mevcut_durum, hedef_durum, kullanici_adi, simdi, notlar),
    )

    baglanti.commit()
    baglanti.close()
    return True, f"{iade_id}: {mevcut_durum} -> {hedef_durum} geçişi kaydedildi."