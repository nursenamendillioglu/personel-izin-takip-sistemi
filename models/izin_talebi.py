"""IzinTalebi model sınıfı.

Durum geçişleri yalnızca bu sınıfın metotlarıyla yapılır; böylece
K7 (yalnızca bekleyen talep değiştirilebilir) tek yerde denetlenir.
"""

from __future__ import annotations

from datetime import date

from models.enums import IzinDurumu, IzinTuru
from models.tarih import isodan_tarih


class IzinTalebi:
    def __init__(
        self,
        id: int,
        personel_id: int,
        tur: IzinTuru,
        baslangic: date,
        bitis: date,
        gun_sayisi: int,
        aciklama: str,
        talep_tarihi: date,
        durum: IzinDurumu = IzinDurumu.BEKLEMEDE,
        yonetici_notu: str = "",
    ):
        self.id = id
        self.personel_id = personel_id
        self.tur = tur
        self.baslangic = baslangic
        self.bitis = bitis
        self.gun_sayisi = gun_sayisi
        self.aciklama = aciklama
        self.talep_tarihi = talep_tarihi
        self.durum = durum
        self.yonetici_notu = yonetici_notu

    # --- Durum ---------------------------------------------------------

    def aktif_mi(self) -> bool:
        """BEKLEMEDE veya ONAYLANDI ise True (çakışma kontrolünde kullanılır)."""
        return self.durum in (IzinDurumu.BEKLEMEDE, IzinDurumu.ONAYLANDI)

    def _beklemede_olmali(self) -> None:
        """K7: Yalnızca bekleyen talepler değiştirilebilir."""
        if self.durum != IzinDurumu.BEKLEMEDE:
            raise ValueError(
                f"Yalnızca bekleyen talepler değiştirilebilir "
                f"(bu talebin durumu: {self.durum.value})."
            )

    def onayla(self) -> None:
        self._beklemede_olmali()
        self.durum = IzinDurumu.ONAYLANDI

    def reddet(self, gerekce: str) -> None:
        self._beklemede_olmali()
        gerekce = (gerekce or "").strip()
        if not gerekce:  # K8
            raise ValueError("Ret gerekçesi boş olamaz.")
        self.durum = IzinDurumu.REDDEDILDI
        self.yonetici_notu = gerekce

    def iptal_et(self) -> None:
        self._beklemede_olmali()
        self.durum = IzinDurumu.IPTAL

    # --- Tarih ---------------------------------------------------------

    def cakisiyor_mu(self, baslangic: date, bitis: date) -> bool:
        """K6: Verilen aralık bu talebin aralığıyla kesişiyor mu?"""
        return self.baslangic <= bitis and baslangic <= self.bitis

    def kapsar_mi(self, tarih: date) -> bool:
        return self.baslangic <= tarih <= self.bitis

    # --- JSON dönüşümü -------------------------------------------------

    def sozluge_cevir(self) -> dict:
        return {
            "id": self.id,
            "personel_id": self.personel_id,
            "tur": self.tur.value,
            "baslangic": self.baslangic.isoformat(),
            "bitis": self.bitis.isoformat(),
            "gun_sayisi": self.gun_sayisi,
            "aciklama": self.aciklama,
            "durum": self.durum.value,
            "talep_tarihi": self.talep_tarihi.isoformat(),
            "yonetici_notu": self.yonetici_notu,
        }

    @classmethod
    def sozlukten_olustur(cls, veri: dict) -> IzinTalebi:
        return cls(
            id=veri["id"],
            personel_id=veri["personel_id"],
            tur=IzinTuru(veri["tur"]),
            baslangic=isodan_tarih(veri["baslangic"]),
            bitis=isodan_tarih(veri["bitis"]),
            gun_sayisi=veri["gun_sayisi"],
            aciklama=veri.get("aciklama", ""),
            talep_tarihi=isodan_tarih(veri["talep_tarihi"]),
            durum=IzinDurumu(veri.get("durum", "BEKLEMEDE")),
            yonetici_notu=veri.get("yonetici_notu", ""),
        )

    def __repr__(self) -> str:
        return (
            f"IzinTalebi(id={self.id}, personel_id={self.personel_id}, "
            f"tur={self.tur.value}, durum={self.durum.value})"
        )
