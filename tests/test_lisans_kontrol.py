"""Lisans kontrolünün sorunlu dosyaları gerçekten yakaladığını denetler."""

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import lisans_kontrol  # noqa: E402

HEADER = "dosya,ad,sahip,lisans,kaynak,degisiklik\n"


class LisansKontrolTest(unittest.TestCase):
    def setUp(self):
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)
        self.put("assets/koltuk.glb")

    def put(self, name, text="x"):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def errors(self, *rows, header=HEADER):
        self.put("assets/KAYNAKLAR.csv", header + "".join(row + "\n" for row in rows))
        return lisans_kontrol.check(self.root)

    def assertOneError(self, errors, text):
        self.assertEqual(len(errors), 1, errors)
        self.assertIn(text, errors[0])

    def test_kayitli_dosya_gecer(self):
        self.assertEqual(self.errors("koltuk.glb,Koltuk,Poly Haven,CC0-1.0,https://polyhaven.com/a/x,"), [])

    def test_kaydi_olmayan_dosya_reddedilir(self):
        self.assertOneError(self.errors(), "kaydı yok")

    def test_izinsiz_lisans_reddedilir(self):
        self.assertOneError(self.errors("koltuk.glb,Koltuk,Biri,Royalty Free,https://ornek.com,"), "izin verilen")

    def test_cc_by_sahipsiz_olamaz(self):
        self.assertOneError(self.errors("koltuk.glb,Koltuk,,CC-BY-4.0,https://ornek.com,"), "'sahip' boş")

    def test_cc0_kaynaksiz_olamaz(self):
        self.assertOneError(self.errors("koltuk.glb,Koltuk,Biri,CC0-1.0,,"), "'kaynak' boş")

    def test_silinen_dosyanin_kaydi_kalamaz(self):
        self.assertOneError(self.errors("koltuk.glb,Koltuk,Proje,OZGUN,,", "masa.glb,Masa,Proje,OZGUN,,"), "dosya yok")

    def test_assets_disindaki_model_reddedilir(self):
        self.put("game/world/masa.glb")
        self.assertOneError(self.errors("koltuk.glb,Koltuk,Proje,OZGUN,,"), "assets/ altında")

    def test_kokteki_model_reddedilir(self):
        self.put("masa.glb")
        self.assertOneError(self.errors("koltuk.glb,Koltuk,Proje,OZGUN,,"), "assets/ altında")

    def test_yalniz_kendi_ekran_goruntulerimiz_gecer(self):
        self.put("tests/goruntu_kontrol.gd", 'const VIEWS := {\n\t"salon": [&"sabah", Vector3.ZERO],\n}\n')
        self.put("tests/goruntu/salon.png")
        self.assertEqual(self.errors("koltuk.glb,Koltuk,Proje,OZGUN,,"), [])
        self.put("tests/goruntu/manzara.png")
        self.assertOneError(self.errors("koltuk.glb,Koltuk,Proje,OZGUN,,"), "goruntu/manzara.png")

    def test_bozuk_tablo_reddedilir(self):
        self.assertTrue(self.errors("koltuk.glb,Koltuk"))
        self.assertTrue(self.errors(header="dosya,lisans\n"))


if __name__ == "__main__":
    unittest.main()
