"""Tarih yardımcıları.

Dosyada tarihler ISO biçiminde (YYYY-AA-GG), ekranda GG.AA.YYYY
biçiminde tutulur (NFR1).
"""

from datetime import date, datetime

EKRAN_BICIMI = "%d.%m.%Y"


def tarih_metni(tarih: date) -> str:
    """date -> "14.12.2026" """
    return tarih.strftime(EKRAN_BICIMI)


def ekrandan_tarih(metin: str) -> date:
    """"14.12.2026" -> date. Biçim hatalıysa ValueError fırlatır."""
    return datetime.strptime(metin.strip(), EKRAN_BICIMI).date()


def isodan_tarih(metin: str) -> date:
    """"2026-12-14" -> date (JSON dosyasından okurken)."""
    return date.fromisoformat(metin)
