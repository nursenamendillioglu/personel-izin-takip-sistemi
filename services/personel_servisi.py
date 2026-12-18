"""Personel kayıtlarıyla ilgili iş kuralları (FR1, FR2.4, K10, K11)."""

from __future__ import annotations

from datetime import date

from models.personel import (
    ROL_PERSONEL,
    ROL_YONETICI,
    VARSAYILAN_IZIN_HAKKI,
    Personel,
)
from storage.dosya_yoneticisi import DosyaYoneticisi

EN_FAZLA_IZIN_HAKKI = 30


class PersonelServisi:
    def __init__(self, dosya: DosyaYoneticisi):
        self.dosya = dosya

    # --- Kural kontrolleri (menü alan alan kullanabilsin diye ayrı) -----

    @staticmethod
    def izin_hakki_dogrula(yillik_hak) -> int:
        """K10: Yıllık izin hakkı 0 ile 30 arasında bir tam sayı olmalıdır."""
        if (
            isinstance(yillik_hak, bool)
            or not isinstance(yillik_hak, int)
            or not 0 <= yillik_hak <= EN_FAZLA_IZIN_HAKKI
        ):
            raise ValueError(
                f"Yıllık izin hakkı 0 ile {EN_FAZLA_IZIN_HAKKI} arasında bir tam sayı olmalıdır."
            )
        return yillik_hak

    @staticmethod
    def ise_baslama_dogrula(ise_baslama: date, bugun: date) -> date:
        """K11: İşe başlama tarihi gelecekte olamaz."""
        if ise_baslama > bugun:
            raise ValueError("İşe başlama tarihi gelecekte olamaz.")
        return ise_baslama

    # --- İşlemler ------------------------------------------------------

    def varsayilan_yoneticiyi_olustur(self, bugun: date) -> Personel | None:
        """FR2.4: Dosya boşsa ID'si 1 olan varsayılan yöneticiyi ekler."""
        if self.dosya.oku():
            return None
        yonetici = Personel(
            id=1,
            ad_soyad="Sistem Yöneticisi",
            departman="İnsan Kaynakları",
            ise_baslama=bugun,
            rol=ROL_YONETICI,
            yillik_hak=VARSAYILAN_IZIN_HAKKI,
        )
        self.dosya.yaz([yonetici.sozluge_cevir()])
        return yonetici

    def personel_ekle(
        self,
        ad_soyad: str,
        departman: str,
        ise_baslama: date,
        rol: str,
        yillik_hak: int | None,
        bugun: date,
    ) -> Personel:
        ad_soyad = (ad_soyad or "").strip()
        departman = (departman or "").strip()
        if not ad_soyad:
            raise ValueError("Ad soyad boş olamaz.")
        if not departman:
            raise ValueError("Departman boş olamaz.")
        if rol not in (ROL_PERSONEL, ROL_YONETICI):
            raise ValueError("Rol PERSONEL veya YONETICI olmalıdır.")
        if yillik_hak is None:
            yillik_hak = VARSAYILAN_IZIN_HAKKI
        self.izin_hakki_dogrula(yillik_hak)  # K10
        self.ise_baslama_dogrula(ise_baslama, bugun)  # K11

        personel = Personel(
            id=self.dosya.yeni_id(),
            ad_soyad=ad_soyad,
            departman=departman,
            ise_baslama=ise_baslama,
            rol=rol,
            yillik_hak=yillik_hak,
        )
        kayitlar = self.dosya.oku()
        kayitlar.append(personel.sozluge_cevir())
        self.dosya.yaz(kayitlar)
        return personel

    def personelleri_listele(self) -> list[Personel]:
        personeller = [Personel.sozlukten_olustur(k) for k in self.dosya.oku()]
        return sorted(personeller, key=lambda p: p.id)

    def personel_getir(self, id: int) -> Personel | None:
        for kayit in self.dosya.oku():
            if kayit["id"] == id:
                return Personel.sozlukten_olustur(kayit)
        return None

    def personeli_guncelle(self, personel: Personel) -> None:
        kayitlar = self.dosya.oku()
        for sira, kayit in enumerate(kayitlar):
            if kayit["id"] == personel.id:
                kayitlar[sira] = personel.sozluge_cevir()
                self.dosya.yaz(kayitlar)
                return
        raise ValueError(f"{personel.id} numaralı personel bulunamadı.")
