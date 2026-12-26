#!/bin/bash
# Bütün kontrolleri çalıştırır: lisanslar, betikler ve oyunun testleri.
# Kullanım: tools/kontrol.sh
set -euo pipefail
cd "$(dirname "$0")/.."

python3 tools/lisans_kontrol.py
python3 -m unittest discover --quiet --start-directory tests --pattern 'test_*.py'

# Yeni indirilen repoda ilk içe aktarma, henüz üretilmemiş dil dosyalarını arayıp hata basar.
[ -d .godot ] || godot --headless --path . --import >/dev/null 2>&1 || true

# Dosyaları içe aktarmak uzun bir günlük basar; yalnızca hata varsa gösterilir.
log="$(mktemp)"
trap 'rm -f "$log"' EXIT
if ! godot --headless --path . --import >"$log" 2>&1 || grep -qE 'ERROR:' "$log"; then
	echo "İçe aktarma hatası:"
	grep -A2 -E 'ERROR:' "$log" || cat "$log"
	exit 1
fi

tools/testler.sh "" 6
