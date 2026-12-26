#!/usr/bin/env python3
"""assets/ içindeki her dosyanın lisans kaydını denetler.

Repo herkese açık olduğu için burada duran her dosyayı dağıtmış sayılırız. Bu yüzden
yalnızca aşağıdaki lisanslar kabul edilir ve kaydı olmayan dosya hata sayılır.

Kullanım: python3 tools/lisans_kontrol.py [proje klasörü]
"""

import csv
import re
import sys
from pathlib import Path

LEDGER = "KAYNAKLAR.csv"
COLUMNS = ["dosya", "ad", "sahip", "lisans", "kaynak", "degisiklik"]

# Lisans -> doldurulması zorunlu sütunlar
LICENSES = {
    "OZGUN": ["sahip"],  # bu proje için bizim ürettiklerimiz
    "CC0-1.0": ["kaynak"],
    "CC-BY-3.0": ["ad", "sahip", "kaynak"],
    "CC-BY-4.0": ["ad", "sahip", "kaynak"],
}

# Bu türler yalnızca assets/ altında durabilir; yoksa kontrolden kaçarlar.
MEDIA = {".glb", ".gltf", ".fbx", ".obj", ".blend", ".png", ".jpg", ".jpeg", ".webp", ".svg",
         ".exr", ".hdr", ".wav", ".ogg", ".mp3", ".ttf", ".otf"}
SKIPPED_DIRS = {".git", ".godot", "build", "docs", "assets"}

# Oyunun kendi ekran görüntüleri burada durabilir, ama yalnızca bu betiğin çektiği odaların adıyla.
SCREENSHOTS = "tests/goruntu"
SCREENSHOT_SCRIPT = "tests/goruntu_kontrol.gd"


def read_ledger(path):
    """Kayıt satırlarını ve dosya biçimindeki hataları döndürür."""
    if not path.is_file():
        return {}, [f"{path.name} bulunamadı"]
    rows, errors = {}, []
    with path.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != COLUMNS:
            return {}, [f"{path.name} başlığı şöyle olmalı: {','.join(COLUMNS)}"]
        for number, row in enumerate(reader, start=2):
            if None in row or None in row.values():
                errors.append(f"{path.name} {number}. satır: sütun sayısı yanlış")
                continue
            row = {key: value.strip() for key, value in row.items()}
            if row["dosya"] in rows:
                errors.append(f"{row['dosya']}: iki kez kaydedilmiş")
            rows[row["dosya"]] = row
    return rows, errors


def own_screenshots(root):
    """Oda görüntüsü betiğinin ürettiği dosyalar."""
    script = root / SCREENSHOT_SCRIPT
    if not script.is_file():
        return set()
    names = re.findall(r'^\t"(\w+)": \[&"', script.read_text(encoding="utf-8"), re.MULTILINE)
    return {root / SCREENSHOTS / f"{name}.png" for name in names}


def check(root):
    """Bulunan bütün hataları liste olarak döndürür; boş liste sorun yok demektir."""
    root = Path(root)
    assets = root / "assets"
    rows, errors = read_ledger(assets / LEDGER)

    files = {
        path.relative_to(assets).as_posix()
        for path in assets.rglob("*")
        if path.is_file() and path.name not in {LEDGER, ".DS_Store", ".gdignore"}
        and path.suffix not in {".import", ".uid"}
    }
    errors += [f"assets/{name}: kaydı yok" for name in sorted(files - rows.keys())]
    errors += [f"assets/{name}: kayıtlı ama dosya yok" for name in sorted(rows.keys() - files)]

    for name, row in sorted(rows.items()):
        required = LICENSES.get(row["lisans"])
        if required is None:
            errors.append(f"assets/{name}: '{row['lisans']}' izin verilen bir lisans değil "
                          f"({', '.join(LICENSES)})")
            continue
        errors += [f"assets/{name}: {row['lisans']} için '{column}' boş olamaz"
                   for column in required if not row[column]]

    ours = own_screenshots(root)
    for entry in sorted(root.iterdir()):
        if entry.name in SKIPPED_DIRS:
            continue
        paths = sorted(entry.rglob("*")) if entry.is_dir() else [entry]
        errors += [f"{path.relative_to(root).as_posix()}: model, doku, ses ve yazı tipleri assets/ altında durmalı"
                   for path in paths if path.suffix.lower() in MEDIA and path not in ours]
    return errors


def main():
    root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    errors = check(root)
    for error in errors:
        print(f"  HATA  {error}")
    print("Lisans kontrolü: " + (f"{len(errors)} hata" if errors else "sorun yok"))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
