import tkinter as tk
from src.ui.app import GirisPenceresi, IkinciTurUygulamasi

def main():
    kok = tk.Tk()
    def ekran_temizle():
        for w in kok.winfo_children():
            w.destroy()
    def giris_ac():
        ekran_temizle()
        GirisPenceresi(kok, uygulama_ac)
    def uygulama_ac(kullanici):
        ekran_temizle()
        IkinciTurUygulamasi(kok, kullanici, giris_ac)
    giris_ac()
    kok.mainloop()

if __name__ == "__main__":
    main()