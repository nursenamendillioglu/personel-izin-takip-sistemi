"""Personel model sınıfı."""

from __future__ import annotations

from datetime import date

from models.tarih import isodan_tarih

ROL_PERSONEL = "PERSONEL"
ROL_YONETICI = "YONETICI"
VARSAYILAN_IZIN_HAKKI = 14


class Personel:
    """Sistemde kayıtlı bir çalışan. Yönetici de bu sınıfın bir nesnesidir."""

    def __init__(
        self,
        id: int,
        ad_soyad: str,
        departman: str,
        ise_baslama: date,
        rol: str,
        yillik_hak: int = VARSAYILAN_IZIN_HAKKI,
        kullanilan: int = 0,
    ):
        self.id = id
        self.ad_soyad = ad_soyad
        self.departman = departman
        self.ise_baslama = ise_baslama
        self.rol = rol
        self.yillik_hak = yillik_hak
        self.kullanilan = kullanilan

    def kalan_bakiye(self) -> int:
        return self.yillik_hak - self.kullanilan

    def yonetici_mi(self) -> bool:
        return self.rol == ROL_YONETICI

    def bakiyeden_dus(self, gun: int) -> None:
        """Onaylanan yıllık izin gününü kullanılan izne ekler."""
        if gun < 0:
            raise ValueError("Düşülecek gün sayısı negatif olamaz.")
        if gun > self.kalan_bakiye():
            raise ValueError(
                f"Personelin bakiyesi bu talep için yetersiz "
                f"(kalan {self.kalan_bakiye()} gün, talep {gun} gün)."
            )
        self.kullanilan += gun

    def sozluge_cevir(self) -> dict:
        return {
            "id": self.id,
            "ad_soyad": self.ad_soyad,
            "departman": self.departman,
            "ise_baslama": self.ise_baslama.isoformat(),
            "rol": self.rol,
            "yillik_hak": self.yillik_hak,
            "kullanilan": self.kullanilan,
        }

    @classmethod
    def sozlukten_olustur(cls, veri: dict) -> Personel:
        return cls(
            id=veri["id"],
            ad_soyad=veri["ad_soyad"],
            departman=veri["departman"],
            ise_baslama=isodan_tarih(veri["ise_baslama"]),
            rol=veri["rol"],
            yillik_hak=veri.get("yillik_hak", VARSAYILAN_IZIN_HAKKI),
            kullanilan=veri.get("kullanilan", 0),
        )

    def __repr__(self) -> str:
        return f"Personel(id={self.id}, ad_soyad={self.ad_soyad!r}, rol={self.rol})"
