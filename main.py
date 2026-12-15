"""
MODÜL: Ana Uygulama Başlatıcı (Entry Point)
AMAÇ: Veritabanını hazırlar ve rol bazlı kullanıcı giriş ekranını başlatır.
"""

import tkinter as tk
from data.generate_data import sentetik_veri_uret
from src.ui.app import GirisPenceresi, IkinciTurUygulamasi

if __name__ == "__main__":
    sentetik_veri_uret()
    kok = tk.Tk()

    def ekrani_temizle():
        for w in kok.winfo_children():
            w.destroy()

    def girise_don():
        ekrani_temizle()
        GirisPenceresi(kok, uygulamayi_ac)

    def uygulamayi_ac(kullanici: dict):
        ekrani_temizle()
        IkinciTurUygulamasi(kok, kullanici, girise_don)

    girise_don()
    kok.mainloop()