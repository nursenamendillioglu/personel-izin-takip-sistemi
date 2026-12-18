"""K1–K11 iş kurallarının birim testleri (NFR6).

Her test geçici bir klasörde çalışır, gerçek veri dosyalarına dokunmaz.
"Bugün" tarihi sabittir: 27.11.2026 (Cuma).

Çalıştırmak için proje klasöründe:  python -m unittest -v
"""

import json
import tempfile
import unittest
from datetime import date
from pathlib import Path

from models.enums import IzinDurumu, IzinTuru
from models.izin_talebi import IzinTalebi
from models.personel import ROL_PERSONEL, ROL_YONETICI, Personel
from services.izin_servisi import IzinServisi
from services.personel_servisi import PersonelServisi
from storage.dosya_yoneticisi import DosyaYoneticisi

BUGUN = date(2026, 11, 27)  # Cuma
PAZARTESI = date(2026, 11, 30)
CUMA = date(2026, 12, 4)
CUMARTESI = date(2026, 11, 28)
PAZAR = date(2026, 11, 29)


class TemelKurulum(unittest.TestCase):
    """Her testte: varsayılan yönetici (ID 1), Ayşe (ID 2, hak 14),
    Mehmet (ID 3, hak 20)."""

    def setUp(self):
        self._gecici = tempfile.TemporaryDirectory()
        self.klasor = Path(self._gecici.name)
        self.personel_dosyasi = DosyaYoneticisi(self.klasor / "personeller.json")
        self.talep_dosyasi = DosyaYoneticisi(self.klasor / "izin_talepleri.json")
        self.ps = PersonelServisi(self.personel_dosyasi)
        self.iz = IzinServisi(self.talep_dosyasi, self.ps)
        self.ps.varsayilan_yoneticiyi_olustur(BUGUN)
        self.ayse = self.ps.personel_ekle(
            "Ayşe Kaya", "Muhasebe", date(2023, 3, 1), ROL_PERSONEL, None, BUGUN
        )
        self.mehmet = self.ps.personel_ekle(
            "Mehmet Demir", "Bilgi İşlem", date(2015, 9, 10), ROL_PERSONEL, 20, BUGUN
        )

    def tearDown(self):
        self._gecici.cleanup()

    def yillik(self, personel, baslangic, bitis):
        return self.iz.talep_olustur(
            personel.id, IzinTuru.YILLIK, baslangic, bitis, "test", BUGUN
        )

    def mazeret(self, personel, baslangic, bitis):
        return self.iz.talep_olustur(
            personel.id, IzinTuru.MAZERET, baslangic, bitis, "test", BUGUN
        )


class TarihKurallari(TemelKurulum):
    def test_K1_bitis_baslangictan_once_olamaz(self):
        with self.assertRaisesRegex(ValueError, "Bitiş tarihi"):
            self.yillik(self.ayse, CUMA, PAZARTESI)

    def test_K2_baslangic_bugunden_once_olamaz(self):
        with self.assertRaisesRegex(ValueError, "bugünden önce"):
            self.yillik(self.ayse, date(2026, 11, 26), CUMA)

    def test_K2_bugun_baslayan_talep_kabul_edilir(self):
        talep = self.yillik(self.ayse, BUGUN, BUGUN)
        self.assertEqual(talep.gun_sayisi, 1)

    def test_K3_is_gunu_hafta_sonunu_saymaz(self):
        self.assertEqual(self.iz.is_gunu_hesapla(PAZARTESI, CUMA), 5)
        self.assertEqual(self.iz.is_gunu_hesapla(BUGUN, PAZARTESI), 2)  # Cuma–Pzt
        self.assertEqual(self.iz.is_gunu_hesapla(CUMARTESI, PAZAR), 0)
        self.assertEqual(
            self.iz.is_gunu_hesapla(date(2026, 12, 14), date(2026, 12, 18)), 5
        )

    def test_K3_yalnizca_hafta_sonu_talebi_olusturulamaz(self):
        with self.assertRaisesRegex(ValueError, "iş günü yok"):
            self.yillik(self.ayse, CUMARTESI, PAZAR)


class BakiyeVeTurKurallari(TemelKurulum):
    def test_K4_bakiyeyi_asan_yillik_izin_reddedilir(self):
        # 30.11–18.12 = 15 iş günü, Ayşe'nin hakkı 14
        with self.assertRaisesRegex(ValueError, "Kalan bakiyeniz 14 gün, talebiniz 15"):
            self.yillik(self.ayse, PAZARTESI, date(2026, 12, 18))

    def test_K4_bakiyeye_tam_esit_talep_kabul_edilir(self):
        talep = self.yillik(self.ayse, PAZARTESI, date(2026, 12, 17))
        self.assertEqual(talep.gun_sayisi, 14)

    def test_K4_onay_aninda_bakiye_yeniden_kontrol_edilir(self):
        t1 = self.yillik(self.ayse, PAZARTESI, date(2026, 12, 11))  # 10 gün
        t2 = self.yillik(self.ayse, date(2026, 12, 14), date(2026, 12, 18))  # 5 gün
        self.iz.talep_onayla(t1.id)
        self.assertEqual(self.ps.personel_getir(self.ayse.id).kalan_bakiye(), 4)
        with self.assertRaisesRegex(ValueError, "yetersiz"):
            self.iz.talep_onayla(t2.id)
        # Hata sonrası hiçbir şey değişmemeli (NFR3)
        self.assertEqual(self.iz.talepleri_listele()[0].durum, IzinDurumu.BEKLEMEDE)
        self.assertEqual(self.ps.personel_getir(self.ayse.id).kalan_bakiye(), 4)

    def test_K4_onaylanan_yillik_izin_bakiyeden_duser(self):
        talep = self.yillik(self.ayse, date(2026, 12, 14), date(2026, 12, 18))
        self.iz.talep_onayla(talep.id)
        ayse = self.ps.personel_getir(self.ayse.id)
        self.assertEqual((ayse.kullanilan, ayse.kalan_bakiye()), (5, 9))

    def test_K5_mazeret_en_fazla_3_is_gunu(self):
        with self.assertRaisesRegex(ValueError, "en fazla 3 iş günü"):
            self.mazeret(self.ayse, PAZARTESI, date(2026, 12, 3))  # 4 gün
        talep = self.mazeret(self.ayse, PAZARTESI, date(2026, 12, 2))  # 3 gün
        self.assertEqual(talep.gun_sayisi, 3)

    def test_K5_mazeret_bakiyeden_dusmez(self):
        talep = self.mazeret(self.ayse, PAZARTESI, PAZARTESI)
        self.iz.talep_onayla(talep.id)
        self.assertEqual(self.ps.personel_getir(self.ayse.id).kalan_bakiye(), 14)


class CakismaKurali(TemelKurulum):
    def test_K6_bekleyen_talepte_cakisma_engellenir(self):
        t = self.yillik(self.ayse, PAZARTESI, CUMA)
        with self.assertRaisesRegex(ValueError, f"{t.id} numaralı talebinizle"):
            self.mazeret(self.ayse, date(2026, 12, 2), date(2026, 12, 2))

    def test_K6_onayli_talepte_cakisma_engellenir(self):
        t = self.yillik(self.ayse, PAZARTESI, CUMA)
        self.iz.talep_onayla(t.id)
        with self.assertRaises(ValueError):
            self.yillik(self.ayse, CUMA, date(2026, 12, 7))

    def test_K6_reddedilen_veya_iptal_talep_cakisma_sayilmaz(self):
        t1 = self.yillik(self.ayse, PAZARTESI, CUMA)
        self.iz.talep_reddet(t1.id, "Yoğun hafta")
        t2 = self.yillik(self.ayse, PAZARTESI, CUMA)
        self.iz.talep_iptal_et(t2.id, self.ayse.id)
        t3 = self.yillik(self.ayse, PAZARTESI, CUMA)
        self.assertEqual(t3.durum, IzinDurumu.BEKLEMEDE)

    def test_K6_baska_personelin_ayni_tarihleri_cakisma_sayilmaz(self):
        self.yillik(self.ayse, PAZARTESI, CUMA)
        talep = self.yillik(self.mehmet, PAZARTESI, CUMA)
        self.assertEqual(talep.personel_id, self.mehmet.id)


class DurumKurallari(TemelKurulum):
    def test_K7_karara_baglanmis_talep_degistirilemez(self):
        talep = self.yillik(self.ayse, PAZARTESI, CUMA)
        self.iz.talep_onayla(talep.id)
        with self.assertRaisesRegex(ValueError, "Yalnızca bekleyen"):
            self.iz.talep_onayla(talep.id)
        with self.assertRaisesRegex(ValueError, "Yalnızca bekleyen"):
            self.iz.talep_reddet(talep.id, "Geç kaldı")
        with self.assertRaisesRegex(ValueError, "bekleyen talebiniz yok"):
            self.iz.talep_iptal_et(talep.id, self.ayse.id)
        # Bakiye ikinci kez düşmemiş olmalı
        self.assertEqual(self.ps.personel_getir(self.ayse.id).kalan_bakiye(), 9)

    def test_K8_ret_gerekcesi_zorunlu(self):
        talep = self.yillik(self.ayse, PAZARTESI, CUMA)
        for bos in ("", "   "):
            with self.assertRaisesRegex(ValueError, "gerekçesi boş"):
                self.iz.talep_reddet(talep.id, bos)
        reddedilen = self.iz.talep_reddet(talep.id, "Yıl sonu sayımı haftası")
        self.assertEqual(reddedilen.durum, IzinDurumu.REDDEDILDI)
        self.assertEqual(reddedilen.yonetici_notu, "Yıl sonu sayımı haftası")

    def test_K9_baskasinin_talebi_iptal_edilemez(self):
        talep = self.yillik(self.ayse, PAZARTESI, CUMA)
        with self.assertRaisesRegex(ValueError, "bekleyen talebiniz yok"):
            self.iz.talep_iptal_et(talep.id, self.mehmet.id)
        self.assertEqual(self.iz.talep_iptal_et(talep.id, self.ayse.id).durum, IzinDurumu.IPTAL)

    def test_K9_personel_yalnizca_kendi_taleplerini_gorur(self):
        self.yillik(self.ayse, PAZARTESI, CUMA)
        self.yillik(self.mehmet, PAZARTESI, CUMA)
        talepler = self.iz.personelin_talepleri(self.ayse.id)
        self.assertEqual([t.personel_id for t in talepler], [self.ayse.id])


class PersonelKurallari(TemelKurulum):
    def test_FR2_4_varsayilan_yonetici_bir_kez_olusur(self):
        yonetici = self.ps.personel_getir(1)
        self.assertTrue(yonetici.yonetici_mi())
        self.assertIsNone(self.ps.varsayilan_yoneticiyi_olustur(BUGUN))
        self.assertEqual(len(self.ps.personelleri_listele()), 3)

    def test_K10_izin_hakki_0_ile_30_arasinda_tam_sayi(self):
        for gecersiz in (-1, 31, 14.5, "14", True):
            with self.assertRaisesRegex(ValueError, "0 ile 30"):
                self.ps.personel_ekle("Ali Veli", "Satış", BUGUN, ROL_PERSONEL, gecersiz, BUGUN)
        for gecerli in (0, 30):
            p = self.ps.personel_ekle("Ali Veli", "Satış", BUGUN, ROL_PERSONEL, gecerli, BUGUN)
            self.assertEqual(p.yillik_hak, gecerli)

    def test_K11_ise_baslama_gelecekte_olamaz(self):
        with self.assertRaisesRegex(ValueError, "gelecekte olamaz"):
            self.ps.personel_ekle(
                "Ali Veli", "Satış", date(2026, 11, 28), ROL_PERSONEL, None, BUGUN
            )

    def test_bos_alanlar_kabul_edilmez(self):
        with self.assertRaisesRegex(ValueError, "Ad soyad"):
            self.ps.personel_ekle("  ", "Satış", BUGUN, ROL_PERSONEL, None, BUGUN)
        with self.assertRaisesRegex(ValueError, "Departman"):
            self.ps.personel_ekle("Ali Veli", "", BUGUN, ROL_PERSONEL, None, BUGUN)

    def test_yeni_personel_varsayilanlari(self):
        p = self.ps.personel_ekle("Zeynep Arslan", "Satış", date(2024, 6, 15), ROL_YONETICI, None, BUGUN)
        self.assertEqual((p.id, p.yillik_hak, p.kullanilan), (4, 14, 0))
        self.assertTrue(self.ps.personel_getir(4).yonetici_mi())


class Raporlar(TemelKurulum):
    def test_izin_ozeti(self):
        t1 = self.yillik(self.ayse, date(2026, 12, 14), date(2026, 12, 18))
        self.iz.talep_onayla(t1.id)
        self.yillik(self.mehmet, date(2026, 12, 21), date(2026, 12, 23))
        ozet = {satir["personel"].id: satir for satir in self.iz.izin_ozeti()}
        self.assertEqual(
            (ozet[2]["hak"], ozet[2]["kullanilan"], ozet[2]["kalan"], ozet[2]["bekleyen"]),
            (14, 5, 9, 0),
        )
        self.assertEqual((ozet[3]["kalan"], ozet[3]["bekleyen"]), (20, 1))

    def test_bugun_izinde_olanlar_ve_donus_tarihi(self):
        t = self.yillik(self.mehmet, PAZARTESI, CUMA)
        self.iz.talep_onayla(t.id)
        self.yillik(self.ayse, PAZARTESI, CUMA)  # onaylanmadı, listede olmamalı
        sonuc = self.iz.bugun_izinde_olanlar(date(2026, 12, 2))
        self.assertEqual([s["personel"].ad_soyad for s in sonuc], ["Mehmet Demir"])
        # Cuma biten iznin dönüşü Pazartesi
        self.assertEqual(sonuc[0]["donus_tarihi"], date(2026, 12, 7))
        self.assertEqual(self.iz.bugun_izinde_olanlar(date(2026, 12, 5)), [])


class ModelVeVeriKatmani(TemelKurulum):
    def test_cakisiyor_mu_ve_kapsar_mi(self):
        t = IzinTalebi(1, 2, IzinTuru.YILLIK, PAZARTESI, CUMA, 5, "", BUGUN)
        self.assertTrue(t.cakisiyor_mu(CUMA, date(2026, 12, 8)))
        self.assertTrue(t.cakisiyor_mu(BUGUN, PAZARTESI))
        self.assertFalse(t.cakisiyor_mu(date(2026, 12, 5), date(2026, 12, 8)))
        self.assertTrue(t.kapsar_mi(date(2026, 12, 2)))
        self.assertFalse(t.kapsar_mi(BUGUN))

    def test_sozluk_donusumu_kayipsiz(self):
        t = IzinTalebi(
            7, 2, IzinTuru.MAZERET, PAZARTESI, PAZARTESI, 1, "Doktor", BUGUN,
            IzinDurumu.REDDEDILDI, "Uygun değil",
        )
        geri = IzinTalebi.sozlukten_olustur(t.sozluge_cevir())
        self.assertEqual(geri.sozluge_cevir(), t.sozluge_cevir())
        p = Personel(5, "Ali Veli", "Satış", BUGUN, ROL_PERSONEL, 20, 3)
        self.assertEqual(Personel.sozlukten_olustur(p.sozluge_cevir()).sozluge_cevir(), p.sozluge_cevir())

    def test_dosya_yoksa_olusturulur_ve_yeni_id(self):
        dosya = DosyaYoneticisi(self.klasor / "alt" / "yeni.json")
        self.assertEqual(dosya.oku(), [])
        self.assertEqual(dosya.yeni_id(), 1)
        dosya.yaz([{"id": 3}, {"id": 8}])
        self.assertEqual(dosya.yeni_id(), 9)
        self.assertFalse((self.klasor / "alt" / "yeni.json.tmp").exists())

    def test_bozuk_dosya_anlasilir_hata_verir(self):
        bozuk = self.klasor / "bozuk.json"
        bozuk.write_text("{ bu json değil", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "okunamadı"):
            DosyaYoneticisi(bozuk).oku()

    def test_NFR3_onay_iki_dosyaya_birlikte_yazilir(self):
        talep = self.yillik(self.ayse, PAZARTESI, CUMA)
        self.iz.talep_onayla(talep.id)
        # Dosyaları baştan okuyarak kontrol et
        talepler = json.loads((self.klasor / "izin_talepleri.json").read_text(encoding="utf-8"))
        personeller = json.loads((self.klasor / "personeller.json").read_text(encoding="utf-8"))
        self.assertEqual(talepler[0]["durum"], "ONAYLANDI")
        ayse = next(p for p in personeller if p["id"] == self.ayse.id)
        self.assertEqual(ayse["kullanilan"], 5)

    def test_turkce_karakterler_dosyada_okunur_halde(self):
        icerik = (self.klasor / "personeller.json").read_text(encoding="utf-8")
        self.assertIn("Ayşe Kaya", icerik)


if __name__ == "__main__":
    unittest.main()
