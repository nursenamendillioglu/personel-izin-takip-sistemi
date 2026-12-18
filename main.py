"""Personel İzin Takip Sistemi — başlangıç noktası.

Çalıştırmak için:  python main.py
İlk girişte varsayılan yönetici ID'si: 1
"""

from datetime import date
from pathlib import Path

from services.izin_servisi import IzinServisi
from services.personel_servisi import PersonelServisi
from storage.dosya_yoneticisi import DosyaYoneticisi
from ui.menu_kontrolcusu import MenuKontrolcusu

VERI_KLASORU = Path(__file__).resolve().parent / "veri"


def main() -> None:
    # Nesneler bir kez oluşturulup birbirine bağlanır (Dependency Injection)
    personel_dosyasi = DosyaYoneticisi(VERI_KLASORU / "personeller.json")
    talep_dosyasi = DosyaYoneticisi(VERI_KLASORU / "izin_talepleri.json")
    personel_servisi = PersonelServisi(personel_dosyasi)
    izin_servisi = IzinServisi(talep_dosyasi, personel_servisi)
    personel_servisi.varsayilan_yoneticiyi_olustur(date.today())  # FR2.4

    try:
        MenuKontrolcusu(personel_servisi, izin_servisi).baslat()
    except (KeyboardInterrupt, EOFError):
        print("\nProgram kapatıldı.")


if __name__ == "__main__":
    main()
