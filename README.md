# Personel İzin Takip Sistemi

Yazılım İnşası dersi dönem projesi. Python 3.10 veya üzeri gerekir; ek paket kurulumu gerekmez (yalnızca standart kütüphane).

## Çalıştırma

Proje klasöründe:

```
python main.py
```

Windows'ta `python` çalışmazsa `py main.py` deneyin.

- İlk açılışta varsayılan yönetici oluşturulur. Giriş ID'si: **1**
- Yönetici menüsünden personel ekleyin; her personel kendisine verilen ID ile giriş yapar.
- Veriler `veri/` klasöründeki `personeller.json` ve `izin_talepleri.json` dosyalarında tutulur. Program bu dosyaları ilk açılışta kendisi oluşturur.
- Sıfırdan başlamak için `veri/` klasörünü silmeniz yeterlidir.

## Testler

```
python -m unittest -v
```

`tests/test_izin_kurallari.py` içindeki 32 test, K1–K11 iş kurallarını, raporları ve veri katmanını doğrular. Testler geçici bir klasörde çalışır, `veri/` klasörüne dokunmaz.

## Klasör yapısı

```
personel_izin_takip/
├── main.py                      # Nesneleri oluşturur, menüyü başlatır
├── models/
│   ├── enums.py                 # IzinTuru, IzinDurumu
│   ├── personel.py              # Personel
│   ├── izin_talebi.py           # IzinTalebi
│   └── tarih.py                 # GG.AA.YYYY ⇄ date dönüşümleri
├── storage/
│   └── dosya_yoneticisi.py      # JSON okuma/yazma, ID üretimi
├── services/
│   ├── personel_servisi.py      # FR1, FR2.4, K10, K11
│   └── izin_servisi.py          # K1–K9, raporlar
├── ui/
│   └── menu_kontrolcusu.py      # Giriş, menüler, ekranlar
└── tests/
    └── test_izin_kurallari.py   # Birim testleri (unittest)
```

## İş kuralları

| Kural | Açıklama | Nerede |
| --- | --- | --- |
| K1 | Bitiş tarihi başlangıçtan önce olamaz | IzinServisi.talebi_dogrula |
| K2 | Başlangıç tarihi bugünden önce olamaz | IzinServisi.talebi_dogrula |
| K3 | İş günü hesabında Cumartesi/Pazar sayılmaz | IzinServisi.is_gunu_hesapla |
| K4 | Yıllık izin bakiyeyi aşamaz (talepte ve onayda) | IzinServisi.talebi_dogrula, talep_onayla |
| K5 | Mazeret izni en fazla 3 iş günü, bakiyeden düşmez | IzinServisi.talebi_dogrula |
| K6 | Bekleyen/onaylı taleplerle tarih çakışamaz | IzinServisi.cakisma_bul |
| K7 | Yalnızca bekleyen talep değiştirilebilir | IzinTalebi.onayla / reddet / iptal_et |
| K8 | Ret gerekçesi zorunlu | IzinTalebi.reddet |
| K9 | Personel yalnızca kendi taleplerini görür ve iptal eder | IzinServisi.personelin_talepleri, talep_iptal_et |
| K10 | Yıllık izin hakkı 0–30 arası tam sayı | PersonelServisi.izin_hakki_dogrula |
| K11 | İşe başlama tarihi gelecekte olamaz | PersonelServisi.ise_baslama_dogrula |
