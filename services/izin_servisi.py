"""İzin sürecinin iş kuralları (K1–K9) ve raporlar (FR6)."""

from __future__ import annotations

from datetime import date, timedelta

from models.enums import IzinDurumu, IzinTuru
from models.izin_talebi import IzinTalebi
from models.personel import Personel
from models.tarih import tarih_metni
from services.personel_servisi import PersonelServisi
from storage.dosya_yoneticisi import DosyaYoneticisi

MAZERET_EN_FAZLA_GUN = 3


class IzinServisi:
    def __init__(self, dosya: DosyaYoneticisi, personel_servisi: PersonelServisi):
        self.dosya = dosya
        self.personel_servisi = personel_servisi

    # --- Yardımcılar ---------------------------------------------------

    def _talepleri_oku(self) -> list[IzinTalebi]:
        return [IzinTalebi.sozlukten_olustur(k) for k in self.dosya.oku()]

    def _talepleri_yaz(self, talepler: list[IzinTalebi]) -> None:
        self.dosya.yaz([t.sozluge_cevir() for t in talepler])

    @staticmethod
    def _talep_bul(talepler: list[IzinTalebi], talep_id: int) -> IzinTalebi | None:
        for talep in talepler:
            if talep.id == talep_id:
                return talep
        return None

    def _personel_gerekli(self, personel_id: int) -> Personel:
        personel = self.personel_servisi.personel_getir(personel_id)
        if personel is None:
            raise ValueError(f"{personel_id} numaralı personel bulunamadı.")
        return personel

    # --- Hesaplamalar ve kontroller ------------------------------------

    @staticmethod
    def is_gunu_hesapla(baslangic: date, bitis: date) -> int:
        """K3: Aralıktaki günlerden Cumartesi ve Pazar'ı çıkarır."""
        if bitis < baslangic:
            return 0
        gun_sayisi = 0
        gun = baslangic
        while gun <= bitis:
            if gun.weekday() < 5:  # 0 = Pazartesi ... 4 = Cuma
                gun_sayisi += 1
            gun += timedelta(days=1)
        return gun_sayisi

    @staticmethod
    def donus_tarihi(bitis: date) -> date:
        """İznin bitişinden sonraki ilk iş günü."""
        gun = bitis + timedelta(days=1)
        while gun.weekday() >= 5:
            gun += timedelta(days=1)
        return gun

    @staticmethod
    def bakiye_yeterli_mi(personel: Personel, gun: int) -> bool:
        """K4"""
        return gun <= personel.kalan_bakiye()

    def cakisma_bul(
        self, personel_id: int, baslangic: date, bitis: date
    ) -> IzinTalebi | None:
        """K6: Personelin aktif (bekleyen/onaylı) talepleri içinde çakışanı döner."""
        for talep in self._talepleri_oku():
            if (
                talep.personel_id == personel_id
                and talep.aktif_mi()
                and talep.cakisiyor_mu(baslangic, bitis)
            ):
                return talep
        return None

    def talebi_dogrula(
        self,
        personel_id: int,
        tur: IzinTuru,
        baslangic: date,
        bitis: date,
        bugun: date,
    ) -> int:
        """K1–K6'yı sırayla denetler, kaydetmez; iş günü sayısını döner."""
        personel = self._personel_gerekli(personel_id)

        if bitis < baslangic:  # K1
            raise ValueError("Bitiş tarihi, başlangıç tarihinden önce olamaz.")
        if baslangic < bugun:  # K2
            raise ValueError("Başlangıç tarihi bugünden önce olamaz.")

        gun = self.is_gunu_hesapla(baslangic, bitis)  # K3
        if gun == 0:
            raise ValueError("Seçilen aralıkta iş günü yok.")

        if tur == IzinTuru.YILLIK and not self.bakiye_yeterli_mi(personel, gun):  # K4
            raise ValueError(
                f"Kalan bakiyeniz {personel.kalan_bakiye()} gün, "
                f"talebiniz {gun} iş günü. Talep oluşturulamadı."
            )
        if tur == IzinTuru.MAZERET and gun > MAZERET_EN_FAZLA_GUN:  # K5
            raise ValueError(
                f"Mazeret izni en fazla {MAZERET_EN_FAZLA_GUN} iş günü olabilir, "
                f"talebiniz {gun} iş günü."
            )

        cakisan = self.cakisma_bul(personel_id, baslangic, bitis)  # K6
        if cakisan is not None:
            raise ValueError(
                f"Bu tarihler {cakisan.id} numaralı talebinizle "
                f"({tarih_metni(cakisan.baslangic)} – {tarih_metni(cakisan.bitis)}) çakışıyor."
            )
        return gun

    # --- Talep işlemleri -----------------------------------------------

    def talep_olustur(
        self,
        personel_id: int,
        tur: IzinTuru,
        baslangic: date,
        bitis: date,
        aciklama: str,
        bugun: date,
    ) -> IzinTalebi:
        gun = self.talebi_dogrula(personel_id, tur, baslangic, bitis, bugun)
        talepler = self._talepleri_oku()
        talep = IzinTalebi(
            id=self.dosya.yeni_id(),
            personel_id=personel_id,
            tur=tur,
            baslangic=baslangic,
            bitis=bitis,
            gun_sayisi=gun,
            aciklama=(aciklama or "").strip(),
            talep_tarihi=bugun,
        )
        talepler.append(talep)
        self._talepleri_yaz(talepler)
        return talep

    def talep_onayla(self, talep_id: int) -> IzinTalebi:
        """Onaylar; yıllık izinse bakiyeyi yeniden denetler (K4) ve düşer.
        Tüm kontroller yazmadan önce yapılır, hata olursa hiçbir dosya
        değişmez (NFR3)."""
        talepler = self._talepleri_oku()
        talep = self._talep_bul(talepler, talep_id)
        if talep is None:
            raise ValueError(f"{talep_id} numaralı talep bulunamadı.")

        talep.onayla()  # K7 (yalnızca bellekte; henüz yazılmadı)
        personel = self._personel_gerekli(talep.personel_id)
        if talep.tur == IzinTuru.YILLIK:
            if not self.bakiye_yeterli_mi(personel, talep.gun_sayisi):  # K4 tekrar
                raise ValueError(
                    f"Personelin bakiyesi bu talep için yetersiz "
                    f"(kalan {personel.kalan_bakiye()} gün, talep {talep.gun_sayisi} gün). "
                    f"Talep beklemede kaldı."
                )
            personel.bakiyeden_dus(talep.gun_sayisi)

        self._talepleri_yaz(talepler)
        if talep.tur == IzinTuru.YILLIK:
            self.personel_servisi.personeli_guncelle(personel)
        return talep

    def talep_reddet(self, talep_id: int, gerekce: str) -> IzinTalebi:
        talepler = self._talepleri_oku()
        talep = self._talep_bul(talepler, talep_id)
        if talep is None:
            raise ValueError(f"{talep_id} numaralı talep bulunamadı.")
        talep.reddet(gerekce)  # K7, K8
        self._talepleri_yaz(talepler)
        return talep

    def talep_iptal_et(self, talep_id: int, personel_id: int) -> IzinTalebi:
        talepler = self._talepleri_oku()
        talep = self._talep_bul(talepler, talep_id)
        if (
            talep is None
            or talep.personel_id != personel_id  # K9
            or talep.durum != IzinDurumu.BEKLEMEDE  # K7
        ):
            raise ValueError("Bu ID ile bekleyen talebiniz yok.")
        talep.iptal_et()
        self._talepleri_yaz(talepler)
        return talep

    # --- Listeleme ve raporlar -----------------------------------------

    def personelin_talepleri(self, personel_id: int) -> list[IzinTalebi]:
        """K9: Yalnızca bu personelin talepleri, yeniden eskiye."""
        talepler = [t for t in self._talepleri_oku() if t.personel_id == personel_id]
        return sorted(talepler, key=lambda t: t.id, reverse=True)

    def talepleri_listele(
        self, durum: IzinDurumu | None = None, eskiden_yeniye: bool = False
    ) -> list[IzinTalebi]:
        talepler = [
            t for t in self._talepleri_oku() if durum is None or t.durum == durum
        ]
        return sorted(talepler, key=lambda t: t.id, reverse=not eskiden_yeniye)

    def izin_ozeti(self) -> list[dict]:
        """FR6.1: Her personel için hak, kullanılan, kalan ve bekleyen talep sayısı."""
        talepler = self._talepleri_oku()
        ozet = []
        for personel in self.personel_servisi.personelleri_listele():
            bekleyen = sum(
                1
                for t in talepler
                if t.personel_id == personel.id and t.durum == IzinDurumu.BEKLEMEDE
            )
            ozet.append(
                {
                    "personel": personel,
                    "hak": personel.yillik_hak,
                    "kullanilan": personel.kullanilan,
                    "kalan": personel.kalan_bakiye(),
                    "bekleyen": bekleyen,
                }
            )
        return ozet

    def bugun_izinde_olanlar(self, bugun: date) -> list[dict]:
        """FR6.2: Bugünü kapsayan onaylı talepler ve dönüş tarihleri."""
        sonuc = []
        for talep in self.talepleri_listele(IzinDurumu.ONAYLANDI, eskiden_yeniye=True):
            if talep.kapsar_mi(bugun):
                sonuc.append(
                    {
                        "talep": talep,
                        "personel": self.personel_servisi.personel_getir(talep.personel_id),
                        "donus_tarihi": self.donus_tarihi(talep.bitis),
                    }
                )
        return sonuc
