"""İzin türü ve izin durumu için sabit değer kümeleri (Enum).

Değerler kodda ve JSON dosyalarında aynı ASCII yazımla tutulur
("IPTAL", "REDDEDILDI"); ekranda gösterilirken `etiket` kullanılır.
"""

from enum import Enum


class IzinTuru(Enum):
    YILLIK = "YILLIK"
    MAZERET = "MAZERET"

    @property
    def etiket(self) -> str:
        """Ekranda gösterilecek Türkçe ad."""
        return {"YILLIK": "Yıllık", "MAZERET": "Mazeret"}[self.value]


class IzinDurumu(Enum):
    BEKLEMEDE = "BEKLEMEDE"
    ONAYLANDI = "ONAYLANDI"
    REDDEDILDI = "REDDEDILDI"
    IPTAL = "IPTAL"
