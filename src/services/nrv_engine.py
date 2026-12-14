"""
MODÜL: Net Gerçekleşebilir Değer (NRV) ve Geri Kazanım Karar Motoru
AMAÇ: İade edilen ürünlerin finansal geri kazanım potansiyelini
      [NRV = Tahmini Satış Fiyatı - (Yenileme Maliyeti + Satış Gideri)] formülüyle hesaplar;
      hijyen şartı, kusur derecesi ve garanti kurallarına göre otomatik nihai aksiyon önerir.
"""


def nrv_hesapla(tahmini_satis_fiyati: float, yenileme_maliyeti: float, satis_gideri: float) -> float:
    return round(float(tahmini_satis_fiyati) - (float(yenileme_maliyeti) + float(satis_gideri)), 2)


def aksiyon_karari_ver(
    kusur_derecesi: str,
    hijyen_uygun_mu: bool,
    iade_nedeni: str,
    liste_fiyati: float,
    birim_maliyet: float,
    tahmini_satis_fiyati: float,
    yenileme_maliyeti: float,
    satis_gideri: float,
) -> dict:
    nrv = nrv_hesapla(tahmini_satis_fiyati, yenileme_maliyeti, satis_gideri)
    geri_kazanim_orani = round((nrv / liste_fiyati) * 100, 1) if liste_fiyati > 0 else 0.0

    # 1. Kural: Hijyen ihlali veya ağır yapısal hasar doğrudan hurdaya gider
    if not hijyen_uygun_mu or kusur_derecesi == "Agir_Hasar_D":
        return {
            "nrv": nrv,
            "geri_kazanim_orani": geri_kazanim_orani,
            "karar": "HURDA_BERTARAF",
            "hedef_lokasyon": "D-04-KAR",
            "gerekce": "Hijyen kuralı ihlali veya D seviyesi ağır hasar nedeniyle yeniden satışa uygun değil.",
        }

    # 2. Kural: Üretim hatası / eksik parça tedarikçi garantisindeyse tedarikçiye iade edilir
    if iade_nedeni in ("Uretim_Hatasi", "Eksik_Parca") and kusur_derecesi in ("Onarilabilir_C", "Hafif_Kozmetik_B"):
        return {
            "nrv": nrv,
            "geri_kazanim_orani": geri_kazanim_orani,
            "karar": "TEDARIKCI_IADE",
            "hedef_lokasyon": "D-04-KAR",
            "gerekce": "Üretim hatası veya eksik parça tedarikçi garanti kapsamında rücu edilmelidir.",
        }

    # 3. Kural: Negatif veya sıfır NRV durumunda tamir ekonomik değildir -> Hurda
    if nrv <= 0:
        return {
            "nrv": nrv,
            "geri_kazanim_orani": geri_kazanim_orani,
            "karar": "HURDA_BERTARAF",
            "hedef_lokasyon": "D-04-KAR",
            "gerekce": f"NRV değeri negatif/sıfır ({nrv:.2f} TL); yenileme ve satış gideri geliri aşıyor.",
        }

    # 4. Kural: Kusursuz A sınıfı ve yüksek NRV -> Birincil Stok
    if kusur_derecesi == "Kusursuz_A" and nrv >= birim_maliyet:
        return {
            "nrv": nrv,
            "geri_kazanim_orani": geri_kazanim_orani,
            "karar": "STOGA_ALINDI",
            "hedef_lokasyon": "A-01-ANA",
            "gerekce": f"Kusursuz kondisyon (A) ve yüksek NRV ({nrv:.2f} TL >= Maliyet {birim_maliyet:.2f} TL); tam fiyatla ana stoğa alınabilir.",
        }

    # 5. Kural: Pozitif NRV ancak kozmetik kusurlu (B) veya onarılmış (C) -> Outlet Satış
    return {
        "nrv": nrv,
        "geri_kazanim_orani": geri_kazanim_orani,
        "karar": "OUTLET_SATIS",
        "hedef_lokasyon": "B-02-OUT",
        "gerekce": f"Pozitif NRV ({nrv:.2f} TL) sağlandı; kozmetik/yenilenmiş ürün olarak Outlet kanalında nakde çevrilmeli.",
    }