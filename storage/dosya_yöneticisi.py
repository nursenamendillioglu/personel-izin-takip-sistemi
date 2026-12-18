"""Veri katmanı: tek bir JSON dosyasına merkezi erişim.

Her veri dosyası için bir DosyaYoneticisi nesnesi oluşturulur
(personeller.json, izin_talepleri.json).
"""

from __future__ import annotations

import json
import os
from pathlib import Path


class DosyaYoneticisi:
    def __init__(self, dosya_yolu: str | Path):
        self.dosya_yolu = str(dosya_yolu)
        yol = Path(self.dosya_yolu)
        # NFR3: Klasör veya dosya yoksa oluştur, içine boş liste yaz.
        yol.parent.mkdir(parents=True, exist_ok=True)
        if not yol.exists():
            self.yaz([])

    def oku(self) -> list[dict]:
        """Dosyadaki tüm kayıtları sözlük listesi olarak döner."""
        dosya_adi = Path(self.dosya_yolu).name
        try:
            with open(self.dosya_yolu, encoding="utf-8") as dosya:
                veri = json.load(dosya)
        except json.JSONDecodeError as hata:
            raise ValueError(f"{dosya_adi} dosyası okunamadı (bozuk JSON).") from hata
        if not isinstance(veri, list):
            raise ValueError(f"{dosya_adi} dosyası okunamadı (liste bekleniyordu).")
        return veri

    def yaz(self, kayitlar: list[dict]) -> None:
        """Kayıtları önce geçici dosyaya yazar, sonra os.replace ile
        asıl dosyanın yerine koyar. Yazma yarıda kalsa bile eski dosya
        sağlam kalır (NFR3)."""
        gecici_yol = self.dosya_yolu + ".tmp"
        with open(gecici_yol, "w", encoding="utf-8") as dosya:
            json.dump(kayitlar, dosya, ensure_ascii=False, indent=2)
            dosya.flush()
            os.fsync(dosya.fileno())
        os.replace(gecici_yol, self.dosya_yolu)

    def yeni_id(self) -> int:
        """En büyük ID + 1; dosya boşsa 1."""
        return max((kayit["id"] for kayit in self.oku()), default=0) + 1
