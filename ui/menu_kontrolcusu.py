"""Sunum katmanı: konsol menüleri ve ekranlar.

Bu sınıf iş kuralı içermez. Yalnızca girdinin biçimini kontrol eder
(sayı mı, tarih GG.AA.YYYY mi, alan boş mu), servisleri çağırır ve
servislerin verdiği sonucu ya da hata mesajını gösterir.
"""

from __future__ import annotations

from datetime import date
from typing import Callable

from models.enums import IzinDurumu, IzinTuru
from models.izin_talebi import IzinTalebi
from models.personel import ROL_PERSONEL, ROL_YONETICI, Personel
from models.tarih import ekrandan_tarih, tarih_metni
from services.izin_servisi import IzinServisi
from services.personel_servisi import PersonelServisi

CIZGI = "-" * 50
CIFT_CIZGI = "=" * 50


class MenuKontrolcusu:
    def __init__(
        self,
        personel_servisi: PersonelServisi,
        izin_servisi: IzinServisi,
        bugun: Callable[[], date] = date.today,
    ):
        self.personel_servisi = personel_servisi
        self.izin_servisi = izin_servisi
        self._bugun = bugun  # Testlerde sabit bir tarih verilebilir (NFR6)

    # =================================================================
    # Ana akış (UC1, UC10)
    # =================================================================

    def baslat(self) -> None:
        while True:
            kullanici = self.giris_ekrani()
            if kullanici is None:
                print("\nProgram kapatıldı. İyi günler!")
                return
            if kullanici.yonetici_mi():
                self.yonetici_menusu(kullanici)
            else:
                self.personel_menusu(kullanici)

    def giris_ekrani(self) -> Personel | None:
        print()
        print("#" * 50)
        print("#" + "PERSONEL İZİN TAKİP SİSTEMİ".center(48) + "#")
        print("#" * 50)
        while True:
            metin = input("Personel ID'nizi girin (Çıkış için 0): ").strip()
            if metin == "0":
                return None
            try:
                personel_id = int(metin)
            except ValueError:
                self._hata("Lütfen sayısal bir ID girin.")
                continue
            try:
                personel = self.personel_servisi.personel_getir(personel_id)
            except ValueError as hata:
                self._hata(hata)
                continue
            if personel is None:
                self._hata("Bu ID ile kayıtlı personel yok.")
                continue
            print(f"\nHoş geldin, {personel.ad_soyad}!")
            return personel

    def personel_menusu(self, personel: Personel) -> None:
        while True:
            personel = self._guncel(personel)
            print()
            print(CIFT_CIZGI)
            print(f" PERSONEL MENÜSÜ — {personel.ad_soyad} (ID: {personel.id})")
            print(f" Kalan yıllık izin: {personel.kalan_bakiye()} gün")
            print(CIFT_CIZGI)
            print(" 1 – İzin Talebi Oluştur")
            print(" 2 – Taleplerimi Görüntüle")
            print(" 3 – Talep İptal Et")
            print(" 0 – Oturumu Kapat")
            print(CIZGI)
            secim = input("Seçiminiz: ").strip()
            if secim == "1":
                self._guvenli(self._talep_olustur_ekrani, personel)
            elif secim == "2":
                self._guvenli(self._taleplerim_ekrani, personel)
            elif secim == "3":
                self._guvenli(self._iptal_ekrani, personel)
            elif secim == "0":
                print(f"Güle güle, {personel.ad_soyad}.")
                return
            else:
                self._hata("Geçersiz seçim. Lütfen menüdeki numaralardan birini girin.")

    def yonetici_menusu(self, yonetici: Personel) -> None:
        while True:
            try:
                bekleyen = len(self.izin_servisi.talepleri_listele(IzinDurumu.BEKLEMEDE))
            except ValueError:
                bekleyen = "?"
            print()
            print(CIFT_CIZGI)
            print(f" YÖNETİCİ MENÜSÜ — {yonetici.ad_soyad} (ID: {yonetici.id})")
            print(f" Bekleyen talep: {bekleyen}")
            print(CIFT_CIZGI)
            print(" 1 – Personel Ekle")
            print(" 2 – Personel Listele")
            print(" 3 – Talep Değerlendir")
            print(" 4 – Tüm Talepleri Listele")
            print(" 5 – Raporlar")
            print(" 0 – Oturumu Kapat")
            print(CIZGI)
            secim = input("Seçiminiz: ").strip()
            ekranlar = {
                "1": self._personel_ekle_ekrani,
                "2": self._personel_listele_ekrani,
                "3": self._degerlendir_ekrani,
                "4": self._tum_talepler_ekrani,
                "5": self._raporlar_ekrani,
            }
            if secim in ekranlar:
                self._guvenli(ekranlar[secim])
            elif secim == "0":
                print(f"Güle güle, {yonetici.ad_soyad}.")
                return
            else:
                self._hata("Geçersiz seçim. Lütfen menüdeki numaralardan birini girin.")

    # =================================================================
    # Personel ekranları (UC2, UC3, UC4)
    # =================================================================

    def _talep_olustur_ekrani(self, personel: Personel) -> None:
        print("\n------------- İZİN TALEBİ OLUŞTUR --------------")
        while True:
            tur = self._secim_sor(
                "İzin türü (1 – Yıllık, 2 – Mazeret) : ",
                {"1": IzinTuru.YILLIK, "2": IzinTuru.MAZERET},
            )
            baslangic = self.tarih_sor("Başlangıç tarihi (GG.AA.YYYY)       : ")
            bitis = self.tarih_sor("Bitiş tarihi (GG.AA.YYYY)           : ")
            aciklama = self.metin_sor("Açıklama                            : ", bos_olabilir=True)
            try:
                gun = self.izin_servisi.talebi_dogrula(
                    personel.id, tur, baslangic, bitis, self._bugun()
                )
                break
            except ValueError as hata:
                self._hata(hata)
                if not self.evet_mi("Tekrar denemek ister misiniz? (E/H): "):
                    return

        kalan = personel.kalan_bakiye()
        print("\n------------------- ÖZET ------------------------")
        print(f"Tür            : {tur.etiket} izin")
        print(f"Tarihler       : {tarih_metni(baslangic)} – {tarih_metni(bitis)}")
        print(f"İş günü        : {gun}")
        if tur == IzinTuru.YILLIK:
            print(f"Kalan bakiye   : {kalan} gün (onaylanırsa {kalan - gun} gün)")
        else:
            print(f"Kalan bakiye   : {kalan} gün (mazeret izni bakiyeden düşmez)")
        print("-" * 49)
        if not self.evet_mi("Talebi göndermek istiyor musunuz? (E/H): "):
            print("Talep gönderilmedi.")
            return
        talep = self.izin_servisi.talep_olustur(
            personel.id, tur, baslangic, bitis, aciklama, self._bugun()
        )
        print(f"\nTalebiniz yöneticiye iletildi. Talep ID: {talep.id}")

    def _taleplerim_ekrani(self, personel: Personel) -> None:
        print("\n------------------- TALEPLERİM ---------------------------------")
        print(
            f"Yıllık hak: {personel.yillik_hak} gün | "
            f"Kullanılan: {personel.kullanilan} gün | "
            f"Kalan: {personel.kalan_bakiye()} gün"
        )
        talepler = self.izin_servisi.personelin_talepleri(personel.id)
        if not talepler:
            print("Henüz izin talebiniz bulunmuyor.")
        else:
            self.tablo_yazdir(
                ["ID", "TÜR", "BAŞLANGIÇ", "BİTİŞ", "GÜN", "DURUM", "NOT"],
                [
                    [
                        t.id,
                        t.tur.etiket,
                        tarih_metni(t.baslangic),
                        tarih_metni(t.bitis),
                        t.gun_sayisi,
                        t.durum.value,
                        t.yonetici_notu,
                    ]
                    for t in talepler
                ],
            )
        self._devam()

    def _iptal_ekrani(self, personel: Personel) -> None:
        print("\n---------------- TALEP İPTAL ET -------------------")
        bekleyenler = sorted(
            (
                t
                for t in self.izin_servisi.personelin_talepleri(personel.id)
                if t.durum == IzinDurumu.BEKLEMEDE
            ),
            key=lambda t: t.id,
        )
        if not bekleyenler:
            print("İptal edilebilecek talebiniz yok.")
            return
        print("Bekleyen talepleriniz:")
        self.tablo_yazdir(
            ["ID", "TÜR", "TARİHLER", "GÜN"],
            [[t.id, t.tur.etiket, self._aralik(t), t.gun_sayisi] for t in bekleyenler],
        )
        while True:
            talep_id = self.sayi_sor("İptal edilecek talep ID (Vazgeçmek için 0): ")
            if talep_id == 0:
                return
            if any(t.id == talep_id for t in bekleyenler):
                break
            self._hata("Bu ID ile bekleyen talebiniz yok.")
        if not self.evet_mi("Emin misiniz? (E/H): "):
            print("İşlem yapılmadı.")
            return
        self.izin_servisi.talep_iptal_et(talep_id, personel.id)
        print("\nTalebiniz iptal edildi.")

    # =================================================================
    # Yönetici ekranları (UC5–UC9)
    # =================================================================

    def _personel_ekle_ekrani(self) -> None:
        print("\n----------------- PERSONEL EKLE ------------------")
        bugun = self._bugun()
        ad_soyad = self.metin_sor("Ad soyad                         : ")
        departman = self.metin_sor("Departman                        : ")
        while True:
            ise_baslama = self.tarih_sor("İşe başlama tarihi (GG.AA.YYYY)  : ")
            try:
                self.personel_servisi.ise_baslama_dogrula(ise_baslama, bugun)  # K11
                break
            except ValueError as hata:
                self._hata(hata)
        rol = self._secim_sor(
            "Rol (1 – Personel, 2 – Yönetici) : ", {"1": ROL_PERSONEL, "2": ROL_YONETICI}
        )
        while True:
            yillik_hak = self.sayi_sor("Yıllık izin hakkı (boş = 14)     : ", bos_olabilir=True)
            if yillik_hak is None:
                break
            try:
                self.personel_servisi.izin_hakki_dogrula(yillik_hak)  # K10
                break
            except ValueError as hata:
                self._hata(hata)
        personel = self.personel_servisi.personel_ekle(
            ad_soyad, departman, ise_baslama, rol, yillik_hak, bugun
        )
        print(f"\nPersonel eklendi. Giriş ID'si: {personel.id}")

    def _personel_listele_ekrani(self) -> None:
        personeller = self.personel_servisi.personelleri_listele()
        print()
        self.tablo_yazdir(
            ["ID", "AD SOYAD", "DEPARTMAN", "ROL", "İŞE BAŞLAMA", "KALAN"],
            [
                [
                    p.id,
                    p.ad_soyad,
                    p.departman,
                    "Yönetici" if p.yonetici_mi() else "Personel",
                    tarih_metni(p.ise_baslama),
                    p.kalan_bakiye(),
                ]
                for p in personeller
            ],
        )
        print(f"Toplam personel: {len(personeller)}")
        self._devam()

    def _degerlendir_ekrani(self) -> None:
        print("\n------------------- BEKLEYEN TALEPLER ----------------------------")
        bekleyenler = self.izin_servisi.talepleri_listele(
            IzinDurumu.BEKLEMEDE, eskiden_yeniye=True
        )
        if not bekleyenler:
            print("Değerlendirilecek talep yok.")
            return
        personeller = {p.id: p for p in self.personel_servisi.personelleri_listele()}
        self.tablo_yazdir(
            ["ID", "PERSONEL", "TÜR", "TARİHLER", "GÜN", "KALAN"],
            [
                [
                    t.id,
                    self._ad(personeller, t),
                    t.tur.etiket,
                    self._aralik(t),
                    t.gun_sayisi,
                    personeller[t.personel_id].kalan_bakiye()
                    if t.personel_id in personeller
                    else "-",
                ]
                for t in bekleyenler
            ],
        )
        while True:
            talep_id = self.sayi_sor("Değerlendirilecek talep ID (Vazgeçmek için 0): ")
            if talep_id == 0:
                return
            talep = next((t for t in bekleyenler if t.id == talep_id), None)
            if talep is not None:
                break
            self._hata("Bu ID ile bekleyen talep yok.")

        ad = self._ad(personeller, talep)
        print(f"\n{ad} — {talep.tur.etiket} izin, {self._aralik(talep)} ({talep.gun_sayisi} iş günü)")
        print(f"Açıklama: {talep.aciklama or '-'}")
        print("1 – Onayla   2 – Reddet   0 – Vazgeç")
        secim = self._secim_sor("Seçiminiz: ", {"1": "onay", "2": "ret", "0": "vazgec"})

        if secim == "onay":
            try:
                self.izin_servisi.talep_onayla(talep.id)
            except ValueError as hata:  # A4: bakiye arada azalmış olabilir
                self._hata(hata)
                return
            if talep.tur == IzinTuru.YILLIK:
                guncel = self.personel_servisi.personel_getir(talep.personel_id)
                print(
                    f"\nTalep onaylandı. {self._iyelik(ad)} kalan bakiyesi: "
                    f"{guncel.kalan_bakiye()} gün."
                )
            else:
                print("\nTalep onaylandı. Mazeret izni bakiyeden düşülmedi.")
        elif secim == "ret":
            gerekce = self.metin_sor("Ret gerekçesi: ")  # K8
            self.izin_servisi.talep_reddet(talep.id, gerekce)
            print("\nTalep reddedildi.")
        else:
            print("İşlem yapılmadı.")

    def _tum_talepler_ekrani(self) -> None:
        print()
        durum = self._secim_sor(
            "Filtre (1 – Tümü, 2 – Beklemede, 3 – Onaylandı, 4 – Reddedildi, 5 – İptal): ",
            {
                "1": None,
                "2": IzinDurumu.BEKLEMEDE,
                "3": IzinDurumu.ONAYLANDI,
                "4": IzinDurumu.REDDEDILDI,
                "5": IzinDurumu.IPTAL,
            },
        )
        talepler = self.izin_servisi.talepleri_listele(durum)
        if not talepler:
            print("Bu durumda talep bulunmuyor.")
            self._devam()
            return
        personeller = {p.id: p for p in self.personel_servisi.personelleri_listele()}
        self.tablo_yazdir(
            ["ID", "PERSONEL", "TÜR", "TARİHLER", "GÜN", "DURUM"],
            [
                [
                    t.id,
                    self._ad(personeller, t),
                    t.tur.etiket,
                    self._aralik(t),
                    t.gun_sayisi,
                    t.durum.value,
                ]
                for t in talepler
            ],
        )
        print(f"Toplam: {len(talepler)} talep")
        self._devam()

    def _raporlar_ekrani(self) -> None:
        print()
        secim = self._secim_sor(
            "Rapor türü (1 – Personel İzin Özeti, 2 – Bugün İzinde Olanlar): ",
            {"1": "ozet", "2": "bugun"},
        )
        if secim == "ozet":
            self.tablo_yazdir(
                ["ID", "AD SOYAD", "DEPARTMAN", "HAK", "KULLANILAN", "KALAN", "BEKLEYEN"],
                [
                    [
                        s["personel"].id,
                        s["personel"].ad_soyad,
                        s["personel"].departman,
                        s["hak"],
                        s["kullanilan"],
                        s["kalan"],
                        s["bekleyen"],
                    ]
                    for s in self.izin_servisi.izin_ozeti()
                ],
            )
        else:
            bugun = self._bugun()
            print(f"------------- BUGÜN İZİNDE OLANLAR ({tarih_metni(bugun)}) -------------")
            liste = self.izin_servisi.bugun_izinde_olanlar(bugun)
            if not liste:
                print("Bugün izinde olan personel yok.")
            else:
                self.tablo_yazdir(
                    ["PERSONEL", "DEPARTMAN", "TÜR", "DÖNÜŞ TARİHİ"],
                    [
                        [
                            s["personel"].ad_soyad if s["personel"] else "-",
                            s["personel"].departman if s["personel"] else "-",
                            s["talep"].tur.etiket,
                            tarih_metni(s["donus_tarihi"]),
                        ]
                        for s in liste
                    ],
                )
                print("Dönüş tarihi, iznin bitişinden sonraki ilk iş günüdür.")
        self._devam()

    # =================================================================
    # Girdi ve çıktı yardımcıları (NFR1)
    # =================================================================

    def tarih_sor(self, mesaj: str) -> date:
        while True:
            metin = input(mesaj)
            try:
                return ekrandan_tarih(metin)
            except ValueError:
                self._hata("Tarihi GG.AA.YYYY biçiminde girin (örnek: 14.12.2026).")

    def sayi_sor(self, mesaj: str, bos_olabilir: bool = False) -> int | None:
        while True:
            metin = input(mesaj).strip()
            if not metin and bos_olabilir:
                return None
            try:
                return int(metin)
            except ValueError:
                self._hata("Lütfen bir tam sayı girin.")

    def metin_sor(self, mesaj: str, bos_olabilir: bool = False) -> str:
        while True:
            metin = input(mesaj).strip()
            if metin or bos_olabilir:
                return metin
            self._hata("Bu alan boş bırakılamaz.")

    def evet_mi(self, mesaj: str) -> bool:
        while True:
            cevap = input(mesaj).strip().upper()
            if cevap in ("E", "EVET"):
                return True
            if cevap in ("H", "HAYIR"):
                return False
            self._hata("Lütfen E (evet) veya H (hayır) girin.")

    def _secim_sor(self, mesaj: str, secenekler: dict):
        while True:
            secim = input(mesaj).strip()
            if secim in secenekler:
                return secenekler[secim]
            self._hata("Geçersiz seçim, lütfen listedeki numaralardan birini girin.")

    @staticmethod
    def tablo_yazdir(basliklar: list, satirlar: list) -> None:
        """Satırları sütunları hizalı bir tablo olarak yazar."""
        genislikler = [len(str(b)) for b in basliklar]
        for satir in satirlar:
            for sira, hucre in enumerate(satir):
                genislikler[sira] = max(genislikler[sira], len(str(hucre)))

        def bicimle(degerler) -> str:
            return " | ".join(
                str(deger).ljust(genislikler[sira]) for sira, deger in enumerate(degerler)
            ).rstrip()

        cizgi = "-" * (sum(genislikler) + 3 * (len(genislikler) - 1))
        print(cizgi)
        print(bicimle(basliklar))
        print(cizgi)
        for satir in satirlar:
            print(bicimle(satir))
        print(cizgi)

    # --- Küçük yardımcılar ---------------------------------------------

    def _guvenli(self, ekran: Callable, *argumanlar) -> None:
        """Ekranı çalıştırır; servisten gelen hata mesajını gösterir,
        program çökmez."""
        try:
            ekran(*argumanlar)
        except ValueError as hata:
            self._hata(hata)

    def _guncel(self, personel: Personel) -> Personel:
        try:
            return self.personel_servisi.personel_getir(personel.id) or personel
        except ValueError:
            return personel

    @staticmethod
    def _hata(mesaj) -> None:
        print(f"HATA: {mesaj}")

    @staticmethod
    def _devam() -> None:
        input("[Enter] Menüye dön")

    @staticmethod
    def _aralik(talep: IzinTalebi) -> str:
        return f"{tarih_metni(talep.baslangic)} – {tarih_metni(talep.bitis)}"

    @staticmethod
    def _ad(personeller: dict, talep: IzinTalebi) -> str:
        personel = personeller.get(talep.personel_id)
        return personel.ad_soyad if personel else f"#{talep.personel_id}"

    @staticmethod
    def _iyelik(ad: str) -> str:
        """Türkçe iyelik eki: "Ayşe Kaya" -> "Ayşe Kaya'nın"."""
        kucuk = ad.replace("I", "ı").replace("İ", "i").lower()
        sesliler = "aeıioöuü"
        son_sesli = next((h for h in reversed(kucuk) if h in sesliler), "e")
        ek = {"a": "ın", "ı": "ın", "e": "in", "i": "in",
              "o": "un", "u": "un", "ö": "ün", "ü": "ün"}[son_sesli]
        if kucuk and kucuk[-1] in sesliler:
            ek = "n" + ek
        return f"{ad}'{ek}"
