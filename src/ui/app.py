"""
MODÜL: IkinciTur Masaüstü Kullanıcı Arayüzü
AMAÇ: Giriş ekranı ve 5 ana modül (İade Talebi & Politika, Kabul & Muayene,
      NRV Karar Motoru, Ürün Kataloğu & Stok, Yönetici Dashboard & Denetim)
"""

import csv
from src.data.database import baglanti_al, sifre_hashle
import tkinter as tk
from datetime import datetime
from tkinter import filedialog, messagebox, ttk

from src.services.nrv_engine import aksiyon_karari_ver, nrv_hesapla
from src.services.state_machine import DURUM_ETIKETLERI, GECERLI_GECISLER, GecersizDurumGecisiHatasi, durum_guncelle

class GirisPenceresi:
    def __init__(self, kok: tk.Tk, basarili_giris_callback):
        self.kok = kok
        self.callback = basarili_giris_callback
        self.kok.title("B06 — IkinciTur | Sistem Girişi")
        self.kok.geometry("420x320")
        self.kok.configure(bg="#1E4620")
        self.kok.resizable(False, False)

        kart = tk.Frame(self.kok, bg="white", padx=28, pady=24)
        kart.place(relx=0.5, rely=0.5, anchor="center", width=360, height=270)

        tk.Label(kart, text="B06 — İkinciTur", bg="white", fg="#1E4620", font=("Segoe UI", 15, "bold")).pack()
        tk.Label(kart, text="Likya Outdoor İade Yönetimi ve Geri Kazanım", bg="white", fg="#52606D", font=("Segoe UI", 9)).pack(pady=(2, 16))
        tk.Label(kart, text="Kullanıcı Adı:", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        baglanti = baglanti_al()
        try:
         kullanicilar = [r[0] for r in baglanti.execute("SELECT kullanici_adi FROM kullanicilar ORDER BY kullanici_id")]
        finally:
         baglanti.close()

        self.kul_giris = ttk.Combobox(kart, values=kullanicilar, font=("Segoe UI", 10))
        self.kul_giris.set(kullanicilar[0] if kullanicilar else "")
        self.kul_giris.pack(fill="x", pady=(2, 10))

        tk.Label(kart, text="Şifre:", bg="white", font=("Segoe UI", 9, "bold")).pack(anchor="w")
        self.sifre_giris = tk.Entry(kart, show="•", font=("Segoe UI", 10))
        self.sifre_giris.insert(0, "1234")
        self.sifre_giris.pack(fill="x", pady=(2, 16))
        self.sifre_giris.bind("<Return>", lambda e: self._giris_kontrol())

        tk.Button(
            kart, text="Giriş Yap", command=self._giris_kontrol,
            bg="#2E6B30", fg="white", font=("Segoe UI", 10, "bold"), relief="flat", pady=6
        ).pack(fill="x")

    def _giris_kontrol(self):
        kul = self.kul_giris.get().strip()
        sifre = self.sifre_giris.get().strip()
        girilen_hash = sifre_hashle(sifre)

        baglanti = baglanti_al()
        try:
            kayit = baglanti.execute(
                "SELECT kullanici_adi, ad_soyad, rol, sifre_hash FROM kullanicilar WHERE kullanici_adi = ?",
                (kul,),
            ).fetchone()
        finally:
            baglanti.close()

        if not kayit or kayit["sifre_hash"] != girilen_hash:
            return messagebox.showerror("Giriş Başarısız", "Kullanıcı adı veya şifre hatalı!")
        self.callback({
            "kullanici_adi": kayit["kullanici_adi"],
            "ad_soyad": kayit["ad_soyad"],
            "rol": kayit["rol"],
        })


class IkinciTurUygulamasi:
    def __init__(self, kok: tk.Tk, kullanici: dict, cikis_callback):
        self.kok = kok
        self.kullanici = kullanici
        self.cikis_callback = cikis_callback
        self.rol = kullanici["rol"]
        self.salt_okunur = self.rol == "Raporlama"

        # Hangi rol hangi hedef durumlara geçiş yapabilir?
        self.rol_izinli_gecisler = {
            "Admin": {
                "TALEP_ALINDI", "DEPODA_TESLIM", "KALITE_KONTROL",
                "ONARIM_BEKLIYOR", "STOGA_ALINDI", "OUTLET_SATIS",
                "TEDARIKCI_IADE", "HURDA_BERTARAF",
            },
            "Operasyon": {
                "DEPODA_TESLIM", "STOGA_ALINDI", "OUTLET_SATIS",
                "TEDARIKCI_IADE", "HURDA_BERTARAF",
            },
            "Kalite_Kontrol": {"KALITE_KONTROL"},
            "Raporlama": set(),
        }

        self.kok.title("B06 — IkinciTur | Likya Outdoor İade Yönetimi ve Geri Kazanım Karar Sistemi")
        self.kok.geometry("1220x710")
        self.kok.resizable(True, True)
        self.kok.configure(bg="#F2F4F3")

        self.arama_metni = tk.StringVar()
        self.durum_filtresi = tk.StringVar(value="TUMU")

        stil = ttk.Style()
        stil.theme_use("clam")
        stil.configure("TNotebook.Tab", padding=[12, 6], font=("Segoe UI", 9, "bold"))
        stil.configure("Treeview", rowheight=24, font=("Segoe UI", 9))
        stil.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background="#E3E8E5")

        self._ust_cubuk_kur()
        self._sekmeleri_kur()
        self.tum_verileri_yenile()

    def _tablo_kur(self, ebeveyn, kolonlar, genislik=140, yukseklik=None):
        tablo = ttk.Treeview(ebeveyn, columns=list(kolonlar.keys()), show="headings", height=yukseklik or 10)
        for k, baslik in kolonlar.items():
            tablo.heading(k, text=baslik)
            tablo.column(k, width=genislik, anchor="w" if k == "urun" else "center")
        tablo.pack(fill="both", expand=True, padx=10, pady=6)
        return tablo

    def _ust_cubuk_kur(self):
        ust = tk.Frame(self.kok, bg="#1E4620", height=54)
        ust.pack(fill="x")
        tk.Label(ust, text="  B06 — İkinciTur | Likya Outdoor", bg="#1E4620", fg="white", font=("Segoe UI", 12, "bold")).pack(side="left", pady=12)

        bilgi = f"Kullanıcı: {self.kullanici['ad_soyad']} ({self.kullanici['rol']})  |  Rol: {self.kullanici['rol'].upper()}"
        tk.Label(ust, text=bilgi, bg="#1E4620", fg="#D9E8DA", font=("Segoe UI", 9, "bold")).pack(side="left", padx=24)

        sag = tk.Frame(ust, bg="#1E4620")
        sag.pack(side="right", padx=12)
        tk.Button(sag, text="Yenile", command=self.tum_verileri_yenile, bg="#2E6B30", fg="white", relief="flat", padx=10, pady=4).pack(side="left", padx=4)
        tk.Button(sag, text="Rol Değiştir / Çıkış", command=self.cikis_callback, bg="#D97706", fg="white", font=("Segoe UI", 9, "bold"), relief="flat", padx=10, pady=4).pack(side="left", padx=4)

    def _sekmeleri_kur(self):
        self.sekmeler = ttk.Notebook(self.kok)
        self.sekmeler.pack(fill="both", expand=True, padx=10, pady=8)

        s1, s2, s3, s4, s5 = [tk.Frame(self.sekmeler, bg="#F2F4F3") for _ in range(5)]
        for sekme, ad in [
            (s1, "1. İade Talebi & Politika"),
            (s2, "2. Kabul & Muayene"),
            (s3, "3. NRV Karar Motoru & Kapanış"),
            (s4, "4. Ürün Kataloğu & Stok"),
            (s5, "5. Yönetici Dashboard & Denetim")
        ]:
            self.sekmeler.add(sekme, text=ad)

        # --- SEKME 1: İADE TALEBİ & POLİTİKA ---
        form1 = tk.LabelFrame(s1, text="Yeni İade Talebi Oluştur", bg="white", padx=12, pady=8, font=("Segoe UI", 9, "bold"))
        form1.pack(fill="x", padx=10, pady=(8, 4))

        self.yeni_siparis = tk.StringVar()
        self.yeni_neden = tk.StringVar(value="Beden_Uyumsuzlugu")
        self.yeni_tarih = tk.StringVar(value=datetime.now().strftime("%Y-%m-%d"))
        self.yeni_aciklama = tk.StringVar()

        tk.Label(form1, text="Sipariş No:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=0, sticky="w", pady=4)
        self.siparis_combo = ttk.Combobox(form1, textvariable=self.yeni_siparis, width=58)
        self.siparis_combo.grid(row=0, column=1, padx=6, pady=4)
        self.siparis_combo.bind("<<ComboboxSelected>>", self._siparis_secildi)

        tk.Label(form1, text="İade Nedeni:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=2, sticky="w", padx=(12, 0))
        ttk.Combobox(form1, textvariable=self.yeni_neden, values=["Beden_Uyumsuzlugu", "Uretim_Hatasi", "Kargo_Hasari", "Vazgecme", "Eksik_Parca"], state="readonly", width=22).grid(row=0, column=3, padx=6)

        tk.Label(form1, text="Talep Tarihi:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=0, column=4, sticky="w", padx=(12, 0))
        tk.Entry(form1, textvariable=self.yeni_tarih, width=14).grid(row=0, column=5, padx=6)

        tk.Label(form1, text="Açıklama:", bg="white", font=("Segoe UI", 9, "bold")).grid(row=1, column=0, sticky="w", pady=4)
        tk.Entry(form1, textvariable=self.yeni_aciklama, width=56).grid(row=1, column=1, columnspan=3, sticky="w", padx=6, pady=4)

        btn_politika = tk.Button(form1, text="Politika Kontrolü Yap & Kaydet", command=self._yeni_iade_olustur, bg="#2E6B30", fg="white", font=("Segoe UI", 9, "bold"), padx=14, pady=4)
        btn_politika.grid(row=1, column=4, columnspan=2, sticky="e", padx=6)
        if self.rol not in ("Admin", "Operasyon"):
            btn_politika.config(state="disabled")

        self.talep_tablo = self._tablo_kur(s1, {
            "id": "İade No", "sip": "Sipariş No", "urun": "Ürün Adı",
            "neden": "İade Nedeni", "tarih": "Talep Tarihi", "durum": "Durum"
        }, 160)

        alt1 = tk.Frame(s1, bg="#F2F4F3")
        alt1.pack(fill="x", padx=10, pady=(0, 8))
        btn_teslim = tk.Button(alt1, text="Seçili Kargoyu Depoda Teslim Al (Onay -> Kabul)", command=self._hizli_teslim_al, bg="#1E4620", fg="white", font=("Segoe UI", 9, "bold"), padx=14, pady=5)
        btn_teslim.pack(side="left")
        if self.rol not in ("Admin", "Operasyon"):
            btn_teslim.config(state="disabled")

        # --- SEKME 2: KABUL & MUAYENE ---
        filtre = tk.Frame(s2, bg="#F2F4F3")
        filtre.pack(fill="x", padx=10, pady=8)
        tk.Label(filtre, text="Ara (ID/SKU/Müşteri):", bg="#F2F4F3").pack(side="left")
        g_ara = tk.Entry(filtre, textvariable=self.arama_metni, width=22)
        g_ara.pack(side="left", padx=6)
        g_ara.bind("<KeyRelease>", lambda e: self.iade_tablosunu_yenile())

        tk.Label(filtre, text="Durum:", bg="#F2F4F3").pack(side="left", padx=(10, 4))
        c_durum = ttk.Combobox(filtre, textvariable=self.durum_filtresi, values=["TUMU"] + list(DURUM_ETIKETLERI.keys()), state="readonly", width=18)
        c_durum.pack(side="left")
        c_durum.bind("<<ComboboxSelected>>", lambda e: self.iade_tablosunu_yenile())

        self.iade_tablo = self._tablo_kur(s2, {
            "id": "İade ID", "sip": "Sipariş ID", "sku": "SKU", "urun": "Ürün Adı",
            "neden": "İade Nedeni", "durum": "Mevcut Durum", "nrv": "NRV (TL)", "karar": "Sistem Önerisi"
        }, 135)
        self.iade_tablo.bind("<<TreeviewSelect>>", self._secili_iade_guncelle)

        alt2 = tk.Frame(s2, bg="white", bd=1, relief="solid", padx=10, pady=8)
        alt2.pack(fill="x", padx=10, pady=(0, 8))
        self.secili_lbl = tk.Label(alt2, text="Seçili: Yok", bg="white", fg="#1E4620", font=("Segoe UI", 9, "bold"))
        self.secili_lbl.pack(side="left", padx=(0, 12))
        self.hedef_secim = ttk.Combobox(alt2, state="readonly", width=20)
        self.hedef_secim.pack(side="left", padx=6)
        self.not_giris = tk.Entry(alt2, width=30)
        self.not_giris.pack(side="left", padx=6)
        btn_durum = tk.Button(alt2, text="Durumu İlerlet", command=self._durum_gecisi_uygula, bg="#1E4620", fg="white", padx=12)
        btn_durum.pack(side="right")
        if self.salt_okunur:
            btn_durum.config(state="disabled", text="Yetki Yok (Salt Okunur)")

        # --- SEKME 3: NRV KARAR MOTORU & KAPANIŞ ---
        sol = tk.LabelFrame(s3, text="Kalite Kontrol & NRV Parametreleri", bg="white", padx=14, pady=10, font=("Segoe UI", 9, "bold"))
        sol.pack(side="left", fill="both", expand=True, padx=10, pady=10)

        self.kk = {
            "id": tk.StringVar(), "kusur": tk.StringVar(value="Hafif_Kozmetik_B"), "neden": tk.StringVar(value="Beden_Uyumsuzlugu"),
            "liste": tk.StringVar(value="4500"), "maliyet": tk.StringVar(value="2100"), "satis": tk.StringVar(value="3200"),
            "yenileme": tk.StringVar(value="250"), "gider": tk.StringVar(value="430"), "hijyen": tk.BooleanVar(value=True)
        }
        alanlar = [
            ("İade ID (Kayıt İçin):", "id", None),
            ("Kusur Derecesi:", "kusur", ["Kusursuz_A", "Hafif_Kozmetik_B", "Onarilabilir_C", "Agir_Hasar_D"]),
            ("İade Nedeni:", "neden", ["Beden_Uyumsuzlugu", "Uretim_Hatasi", "Kargo_Hasari", "Vazgecme", "Eksik_Parca"]),
            ("Liste Fiyatı (TL):", "liste", None), ("Birim Maliyet (TL):", "maliyet", None),
            ("Tahmini Satış (TL):", "satis", None), ("Yenileme Maliyeti (TL):", "yenileme", None), ("Satış Gideri (TL):", "gider", None)
        ]
        for r, (etiket, k, sec) in enumerate(alanlar):
            tk.Label(sol, text=etiket, bg="white").grid(row=r, column=0, sticky="w", pady=5)
            w = ttk.Combobox(sol, textvariable=self.kk[k], values=sec, state="readonly", width=24) if sec else tk.Entry(sol, textvariable=self.kk[k], width=27)
            w.grid(row=r, column=1, sticky="w", padx=8)

        tk.Checkbutton(sol, text="Hijyen ve Güvenlik Onaylı", variable=self.kk["hijyen"], bg="white").grid(row=8, column=0, columnspan=2, sticky="w", pady=8)
        btn_kutu = tk.Frame(sol, bg="white")
        btn_kutu.grid(row=9, column=0, columnspan=2, sticky="w", pady=6)
        tk.Button(btn_kutu, text="NRV Hesapla", command=self._nrv_simule_et, bg="#0F766E", fg="white", padx=12).pack(side="left", padx=(0, 8))
        btn_kaydet = tk.Button(btn_kutu, text="Kararı İadeye Kaydet", command=self._nrv_kaydet, bg="#1E4620", fg="white", padx=12)
        btn_kaydet.pack(side="left")
        if self.rol not in ("Admin", "Kalite_Kontrol"):
            btn_kaydet.config(state="disabled")

        sag = tk.LabelFrame(s3, text="Karar Motoru Sonucu", bg="white", padx=12, pady=10, font=("Segoe UI", 9, "bold"))
        sag.pack(side="right", fill="both", expand=True, padx=10, pady=10)
        self.sonuc_txt = tk.Text(sag, font=("Segoe UI", 10), bg="#F8FAFC", relief="flat", padx=8, pady=8)
        self.sonuc_txt.pack(fill="both", expand=True)
        self._nrv_simule_et()

        # --- SEKME 4: ÜRÜN KATALOĞU & STOK ---
        tk.Label(s4, text="Ürün Kataloğu", bg="#F2F4F3", fg="#1E4620", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=12, pady=(6, 0))
        self.urun_tablo = self._tablo_kur(s4, {
            "sku": "SKU", "urun": "Ürün Adı", "kat": "Kategori",
            "maliyet": "Birim Maliyet (TL)", "liste": "Liste Fiyatı (TL)", "hijyen": "Hijyen Ürünü"
        }, 150)

        tk.Label(s4, text="Depo Stok Hareketleri", bg="#F2F4F3", fg="#1E4620", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=12)
        self.stok_tablo = self._tablo_kur(s4, {
            "hid": "Hareket No", "iid": "İade ID", "sku": "SKU", "urun": "Ürün Adı",
            "raf": "Raf Kodu", "bolge": "Depo Bölgesi", "tur": "Hareket Türü", "tarih": "Tarih"
        }, 130)

        # --- SEKME 5: YÖNETİCİ DASHBOARD & DENETİM ---
        kart_kutu = tk.Frame(s5, bg="#F2F4F3")
        kart_kutu.pack(fill="x", padx=10, pady=8)
        self.kpi = {}
        for i, (k, baslik, renk) in enumerate([
            ("toplam", "Toplam İade", "#1E4620"), ("biten", "Sonuçlanan", "#2E7D32"),
            ("acik", "İşlemde", "#D97706"), ("nrv", "Toplam NRV", "#0F766E"), ("oran", "Ort. Geri Kazanım", "#4338CA")
        ]):
            f = tk.Frame(kart_kutu, bg="white", bd=1, relief="solid", padx=12, pady=8)
            f.grid(row=0, column=i, padx=5, sticky="nsew")
            kart_kutu.columnconfigure(i, weight=1)
            tk.Label(f, text=baslik, bg="white", fg="#52606D", font=("Segoe UI", 9, "bold")).pack(anchor="w")
            lbl = tk.Label(f, text="0", bg="white", fg=renk, font=("Segoe UI", 13, "bold"))
            lbl.pack(anchor="w", pady=(2, 0))
            self.kpi[k] = lbl

        ust_csv = tk.Frame(s5, bg="#F2F4F3")
        ust_csv.pack(fill="x", padx=10, pady=4)
        btn_ice = tk.Button(ust_csv, text="CSV'den İade İçe Aktar", command=self._csv_ice_aktar, bg="#1E4620", fg="white", padx=10)
        btn_ice.pack(side="left", padx=(0, 8))
        if self.rol != "Admin":
            btn_ice.config(state="disabled")
        tk.Button(ust_csv, text="NRV Raporunu CSV Dışa Aktar", command=self._csv_disa_aktar, bg="#2E6B30", fg="white", padx=10).pack(side="left")

        self.ozet_tablo = self._tablo_kur(s5, {"karar": "Karar Kanalı", "adet": "Adet", "liste": "Toplam Liste (TL)", "nrv": "Toplam NRV (TL)", "ort": "Ort. NRV (TL)"}, 180, yukseklik=4)
        tk.Label(s5, text="Pareto Analizi (80/20) — En Çok İade Gelen Ürünler", bg="#F2F4F3", fg="#1E4620", font=("Segoe UI", 9, "bold")).pack(anchor="w", padx=12, pady=(4, 0))
        self.pareto_tablo = self._tablo_kur(s5, {
            "sku": "SKU", "urun": "Ürün Adı", "adet": "İade Adedi",
            "pay": "Oran (%)", "kum": "Kümülatif (%)", "sinif": "ABC Sınıfı"
        }, 160, yukseklik=5)
        self.denetim_tablo = self._tablo_kur(s5, {"lid": "Log ID", "iid": "İade ID", "onceki": "Önceki Durum", "yeni": "Yeni Durum", "kul": "Kullanıcı", "zaman": "Zaman", "not": "Açıklama"}, 145, yukseklik=5)

    def _siparis_secildi(self, _=None):
        secilen = self.yeni_siparis.get()
        if "(" in secilen and ")" in secilen:
            sip_tarih = secilen.split("(")[1].split(")")[0].strip()
            self.yeni_tarih.set(sip_tarih)

    def tum_verileri_yenile(self):
        baglanti = baglanti_al()
        try:
            c = baglanti.cursor()

            siparisler = [
                f"{r[0]} ({r[1]}) | {r[2]}"
                for r in c.execute("SELECT s.siparis_id, s.siparis_tarihi, u.urun_adi FROM siparisler s JOIN urunler u ON s.sku=u.sku ORDER BY s.siparis_id DESC LIMIT 40")
            ]
            self.siparis_combo["values"] = siparisler
            if siparisler and not self.yeni_siparis.get():
                self.yeni_siparis.set(siparisler[0])
                self._siparis_secildi()

            toplam = c.execute("SELECT COUNT(*) FROM iade_talepleri").fetchone()[0]
            biten = c.execute("SELECT COUNT(*) FROM iade_talepleri WHERE mevcut_durum IN ('STOGA_ALINDI','OUTLET_SATIS','TEDARIKCI_IADE','HURDA_BERTARAF')").fetchone()[0]
            top_nrv = c.execute("SELECT COALESCE(SUM(nrv_degeri),0) FROM iade_talepleri WHERE nrv_degeri > 0").fetchone()[0]
            ort_oran = c.execute("SELECT AVG(CASE WHEN u.liste_fiyati>0 THEN (i.nrv_degeri/u.liste_fiyati)*100 ELSE 0 END) FROM iade_talepleri i JOIN urunler u ON i.sku=u.sku WHERE i.nrv_degeri>0").fetchone()[0] or 0

            self.kpi["toplam"].config(text=str(toplam))
            self.kpi["biten"].config(text=str(biten))
            self.kpi["acik"].config(text=str(toplam - biten))
            self.kpi["nrv"].config(text=f"{top_nrv:,.2f} TL")
            self.kpi["oran"].config(text=f"%{ort_oran:.1f}")

            for t in (self.talep_tablo, self.urun_tablo, self.ozet_tablo, self.pareto_tablo, self.stok_tablo, self.denetim_tablo):
                t.delete(*t.get_children())

            for r in c.execute("SELECT i.iade_id, i.siparis_id, u.urun_adi, i.iade_nedeni, i.iade_tarihi, i.mevcut_durum FROM iade_talepleri i JOIN urunler u ON i.sku=u.sku ORDER BY i.rowid DESC"):
                self.talep_tablo.insert("", "end", values=tuple(r))

            for r in c.execute("SELECT * FROM urunler ORDER BY sku"):
                d = dict(r)
                hijyen = d.get("hijyen_urunu_mu", d.get("hijyen_hassas_mi", d.get("hijyen", 0)))
                self.urun_tablo.insert("", "end", values=(
                    d.get("sku", ""), d.get("urun_adi", ""), d.get("kategori", ""),
                    f"{float(d.get('birim_maliyet', 0)):,.2f}", f"{float(d.get('liste_fiyati', 0)):,.2f}",
                    "Evet" if hijyen else "Hayır"
                ))

            for r in c.execute("SELECT i.karar_onerisi, COUNT(*), SUM(u.liste_fiyati), SUM(i.nrv_degeri), AVG(i.nrv_degeri) FROM iade_talepleri i JOIN urunler u ON i.sku=u.sku GROUP BY i.karar_onerisi ORDER BY 4 DESC"):
                self.ozet_tablo.insert("", "end", values=(r[0], r[1], f"{r[2]:,.2f}", f"{r[3]:,.2f}", f"{r[4]:,.2f}"))

            pareto_satirlar = c.execute(
                "SELECT i.sku, u.urun_adi, COUNT(*) AS adet "
                "FROM iade_talepleri i JOIN urunler u ON i.sku = u.sku "
                "GROUP BY i.sku, u.urun_adi ORDER BY adet DESC"
            ).fetchall()
            kum_yuzde = 0.0
            for r in pareto_satirlar:
                oran = (r[2] / toplam * 100) if toplam > 0 else 0
                kum_yuzde += oran
                sinif = "A (%80 Kritik)" if kum_yuzde <= 80.01 else ("B (%15 Orta)" if kum_yuzde <= 95.01 else "C (%5 Düşük)")
                self.pareto_tablo.insert("", "end", values=(r[0], r[1], r[2], f"%{oran:.1f}", f"%{kum_yuzde:.1f}", sinif))

            for r in c.execute("SELECT sh.hareket_id, sh.iade_id, sh.sku, u.urun_adi, sh.lokasyon_kodu, sl.depo_bolgesi, sh.hareket_turu, sh.hareket_tarihi FROM stok_hareketleri sh JOIN urunler u ON sh.sku=u.sku JOIN stok_lokasyonlari sl ON sh.lokasyon_kodu=sl.lokasyon_kodu ORDER BY sh.hareket_id DESC"):
                self.stok_tablo.insert("", "end", values=tuple(r))

            for r in c.execute("SELECT * FROM durum_gecmisi ORDER BY log_id DESC"):
                self.denetim_tablo.insert("", "end", values=tuple(r))
        finally:
            baglanti.close()

        self.iade_tablosunu_yenile()

    def _yeni_iade_olustur(self):
        sip_id = self.yeni_siparis.get().split("(")[0].split("|")[0].strip()
        neden = self.yeni_neden.get()
        talep_tarihi = self.yeni_tarih.get().strip()
        if not sip_id:
            return messagebox.showwarning("Uyarı", "Lütfen geçerli bir Sipariş No seçin.")

        baglanti = None
        try:
            baglanti = baglanti_al()
            sip = baglanti.execute("SELECT sku, siparis_tarihi FROM siparisler WHERE siparis_id = ?", (sip_id,)).fetchone()
            if not sip:
                return messagebox.showerror("Hata", "Girilen Sipariş No sistemde bulunamadı.")

            gun_farki = (datetime.strptime(talep_tarihi, "%Y-%m-%d") - datetime.strptime(sip["siparis_tarihi"], "%Y-%m-%d")).days
            if gun_farki < 0 or gun_farki > 14:
                return messagebox.showwarning("Politika Reddi", f"İade talebi reddedildi!\n\n14 günlük yasal iade süresi aşıldı ({gun_farki} gün geçmiş).")
            yeni_id = f"IAD-2026-{datetime.now().strftime('%H%M%S%f')[:8]}"
            durum = "TALEP_ALINDI"        
            not_metni = self.yeni_aciklama.get().strip() or (f"Politika uygun ({gun_farki} gün)." if durum == "TALEP_ALINDI" else f"14 gün süresi aşıldı ({gun_farki} gün).")

            baglanti.execute(
                "INSERT INTO iade_talepleri (iade_id, siparis_id, sku, iade_tarihi, iade_nedeni, mevcut_durum, sorumlu_kullanici) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (yeni_id, sip_id, sip["sku"], talep_tarihi, neden, durum, self.kullanici["kullanici_adi"])
            )
            baglanti.execute(
                "INSERT INTO durum_gecmisi (iade_id, onceki_durum, yeni_durum, degistiren_kullanici, islem_zamani, notlar) VALUES (?, 'YOK', ?, ?, ?, ?)",
                (yeni_id, durum, self.kullanici["kullanici_adi"], datetime.now().strftime("%Y-%m-%d %H:%M"), not_metni)
            )
            baglanti.commit()
            baglanti.close()
            baglanti = None

            self.yeni_aciklama.set("")
            self.tum_verileri_yenile()
            messagebox.showinfo("Başarıyla Kayıt Yapıldı", f"Başarıyla kayıt yapıldı!\n\nTalep No: {yeni_id}\nDurum: {durum}\nDetay: {not_metni}")
        except ValueError:
            messagebox.showerror("Tarih Hatası", "Tarihi YIL-AY-GÜN formatında girin (Örn: 2026-10-05).")
        except Exception as e:
            messagebox.showerror("Veritabanı Hatası", f"Kayıt sırasında hata oluştu:\n{e}")
        finally:
            if baglanti:
                baglanti.close()

    def _hizli_teslim_al(self):
        secim = self.talep_tablo.selection()
        if not secim:
            return messagebox.showwarning("Uyarı", "Tablodan teslim alınacak bir iade seçin.")
        v = self.talep_tablo.item(secim[0], "values")
        hedef = "ONAYLANDI" if v[5] == "TALEP_ALINDI" else ("DEPODA_TESLIM" if v[5] == "ONAYLANDI" else None)
        if not hedef:
            return messagebox.showinfo("Bilgi", f"Bu kayıt zaten '{v[5]}' aşamasında.")
        try:
            _, mesaj = durum_guncelle(v[0], hedef, self.kullanici["kullanici_adi"], "Hızlı kabul işlemi")
            self.tum_verileri_yenile()
            messagebox.showinfo("Başarıyla Kayıt Yapıldı", f"Başarıyla kayıt yapıldı!\n\n{mesaj}")
        except GecersizDurumGecisiHatasi as h:
            messagebox.showerror("Kural İhlali", str(h))
        except Exception as e:
            messagebox.showerror("Hata", str(e))

    def iade_tablosunu_yenile(self):
        self.iade_tablo.delete(*self.iade_tablo.get_children())
        ara = f"%{self.arama_metni.get().strip()}%"
        durum = self.durum_filtresi.get()
        sorgu = "SELECT i.iade_id, i.siparis_id, i.sku, u.urun_adi, i.iade_nedeni, i.mevcut_durum, i.nrv_degeri, i.karar_onerisi FROM iade_talepleri i JOIN urunler u ON i.sku=u.sku JOIN siparisler s ON i.siparis_id=s.siparis_id WHERE (i.iade_id LIKE ? OR i.sku LIKE ? OR s.musteri_adi LIKE ?)"
        params = [ara, ara, ara]
        if durum != "TUMU":
            sorgu += " AND i.mevcut_durum = ?"
            params.append(durum)
        baglanti = baglanti_al()
        try:
            for r in baglanti.execute(sorgu + " ORDER BY i.rowid DESC", params):
                self.iade_tablo.insert("", "end", values=(r[0], r[1], r[2], r[3], r[4], r[5], f"{r[6]:,.2f}", r[7]))
        finally:
            baglanti.close()

    def _secili_iade_guncelle(self, _=None):
        secim = self.iade_tablo.selection()
        if not secim:
            return
        v = self.iade_tablo.item(secim[0], "values")
        self.secili_lbl.config(text=f"Seçili: {v[0]} ({v[5]})")
        self.kk["id"].set(v[0])

        tum_gecisler = GECERLI_GECISLER.get(v[5], [])
        rol_izni = self.rol_izinli_gecisler.get(self.rol, set())
        izinliler = [d for d in tum_gecisler if d in rol_izni]

        self.hedef_secim["values"] = izinliler
        self.hedef_secim.set(izinliler[0] if izinliler else "")

    def _durum_gecisi_uygula(self):
        secim = self.iade_tablo.selection()
        if not secim or not self.hedef_secim.get():
            return messagebox.showwarning("Uyarı", "Geçerli bir kayıt ve hedef durum seçin.")

        v = self.iade_tablo.item(secim[0], "values")
        iade_id, sku = v[0], v[2]
        hedef = self.hedef_secim.get()

        try:
            _, mesaj = durum_guncelle(iade_id, hedef, self.kullanici["kullanici_adi"], self.not_giris.get().strip() or "Arayüz güncellemesi")

            # Kapanış durumlarında otomatik depo stok hareketi düş
            raf_haritasi = {
                "STOGA_ALINDI": ("A-01-ANA", "BIRINCIL_STOK"),
                "OUTLET_SATIS": ("B-02-OUT", "OUTLET_STOK"),
                "TEDARIKCI_IADE": ("D-04-KAR", "TEDARIKCI_CIKIS"),
                "HURDA_BERTARAF": ("D-04-KAR", "HURDA_CIKIS"),
            }
            if hedef in raf_haritasi:
                lokasyon, hareket_turu = raf_haritasi[hedef]
                baglanti = baglanti_al()
                try:
                    baglanti.execute(
                        "INSERT INTO stok_hareketleri (iade_id, sku, lokasyon_kodu, hareket_turu, hareket_tarihi) VALUES (?, ?, ?, ?, ?)",
                        (iade_id, sku, lokasyon, hareket_turu, datetime.now().strftime("%Y-%m-%d"))
                    )
                    baglanti.commit()
                finally:
                    baglanti.close()

            self.not_giris.delete(0, tk.END)
            self.tum_verileri_yenile()
            messagebox.showinfo("Başarıyla Kayıt Yapıldı", f"Başarıyla kayıt yapıldı!\n\n{mesaj}")
        except GecersizDurumGecisiHatasi as h:
            messagebox.showerror("Kural İhlali", str(h))
        except Exception as e:
            messagebox.showerror("Hata", str(e))

    def _nrv_simule_et(self):
        try:
            s = aksiyon_karari_ver(
                self.kk["kusur"].get(), self.kk["hijyen"].get(), self.kk["neden"].get(),
                float(self.kk["liste"].get()), float(self.kk["maliyet"].get()),
                float(self.kk["satis"].get()), float(self.kk["yenileme"].get()), float(self.kk["gider"].get())
            )
            self.sonuc_txt.delete("1.0", tk.END)
            self.sonuc_txt.insert("1.0", f"NET GERÇEKLEŞEBİLİR DEĞER (NRV): {s['nrv']:,.2f} TL (%{s['geri_kazanim_orani']})\n\nNİHAİ KARAR: {s['karar']}\nHEDEF RAF: {s['hedef_lokasyon']}\n\nGEREKÇE:\n{s['gerekce']}")
            return s
        except ValueError:
            messagebox.showerror("Hata", "Sayısal alanlara geçerli değer girin.")
            return None

    def _nrv_kaydet(self):
        iid = self.kk["id"].get().strip()
        s = self._nrv_simule_et()
        if not iid or not s:
            return messagebox.showwarning("Uyarı", "Önce geçerli bir İade ID girin veya listeden seçin.")
        baglanti = baglanti_al()
        try:
            baglanti.execute("UPDATE iade_talepleri SET tahmini_satis_fiyati=?, yenileme_maliyeti=?, satis_gideri=?, nrv_degeri=?, karar_onerisi=?, sorumlu_kullanici=? WHERE iade_id=?",
                             (float(self.kk["satis"].get()), float(self.kk["yenileme"].get()), float(self.kk["gider"].get()), s["nrv"], s["karar"], self.kullanici["kullanici_adi"], iid))
            baglanti.execute("INSERT INTO kalite_kontrolleri (iade_id, kontrol_tarihi, kusur_derecesi, hijyen_uygun_mu, aciklama) VALUES (?, ?, ?, ?, ?)",
                             (iid, datetime.now().strftime("%Y-%m-%d"), self.kk["kusur"].get(), int(self.kk["hijyen"].get()), s["gerekce"]))
            mevcut = baglanti.execute(
                "SELECT mevcut_durum FROM iade_talepleri WHERE iade_id = ?", (iid,)
            ).fetchone()
            durum_str = mevcut["mevcut_durum"] if mevcut else "BILINMIYOR"
            log_not = f"NRV kaydedildi: {s['nrv']:,.2f} TL | Öneri: {s['karar']}"
            baglanti.execute(
                "INSERT INTO durum_gecmisi (iade_id, onceki_durum, yeni_durum, degistiren_kullanici, islem_zamani, notlar) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (iid, durum_str, durum_str, self.kullanici["kullanici_adi"], datetime.now().strftime("%Y-%m-%d %H:%M:%S"), log_not)
            )
            baglanti.commit()
        finally:
            baglanti.close()
        self.tum_verileri_yenile()
        messagebox.showinfo("Başarıyla Kayıt Yapıldı", f"Başarıyla kayıt yapıldı!\n\n{iid} güncellendi ({s['karar']}).")

    def _csv_ice_aktar(self):
        yol = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if not yol:
            return
        baglanti = baglanti_al()
        try:
            with open(yol, encoding="utf-8") as f:
                for idx, r in enumerate(csv.DictReader(f), 1):
                    nrv = nrv_hesapla(r["tahmini_satis_fiyati"], r["yenileme_maliyeti"], r["satis_gideri"])
                    baglanti.execute("INSERT INTO iade_talepleri (iade_id, siparis_id, sku, iade_tarihi, iade_nedeni, mevcut_durum, tahmini_satis_fiyati, yenileme_maliyeti, satis_gideri, nrv_degeri, karar_onerisi, sorumlu_kullanici) VALUES (?, ?, ?, ?, ?, 'TALEP_ALINDI', ?, ?, ?, ?, 'BEKLEMEDE', ?)",
                                     (f"IAD-CSV-{datetime.now().strftime('%H%M%S')}-{idx}", r["siparis_id"], r["sku"], r["iade_tarihi"], r["iade_nedeni"], float(r["tahmini_satis_fiyati"]), float(r["yenileme_maliyeti"]), float(r["satis_gideri"]), nrv, self.kullanici["kullanici_adi"]))
            baglanti.commit()
        finally:
            baglanti.close()
        self.tum_verileri_yenile()
        messagebox.showinfo("Başarıyla Kayıt Yapıldı", "Başarıyla kayıt yapıldı!\n\nCSV verileri sisteme aktarıldı.")

    def _csv_disa_aktar(self):
        yol = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="ikincitur_nrv_raporu.csv")
        if not yol:
            return
        baglanti = baglanti_al()
        try:
            satirlar = baglanti.execute("SELECT * FROM iade_talepleri").fetchall()
            with open(yol, "w", newline="", encoding="utf-8-sig") as f:
                if satirlar:
                    w = csv.writer(f)
                    w.writerow(satirlar[0].keys())
                    w.writerows(tuple(s) for s in satirlar)
        finally:
            baglanti.close()
        messagebox.showinfo("Tamamlandı", "Rapor dışa aktarıldı.")