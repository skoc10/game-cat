#!/bin/bash
# Kontrolleri çalıştırır, sonra tarayıcı sürümünü build/web/ altına çıkarır.
# Kullanım: tools/web_surum.sh [hizli]   (hizli: kontrolleri atlar)
#
# Oyunun iki büyük dosyası sıkıştırılır; sayfa (web/sayfa.html) indirirken açar. GitHub tek dosyada
# 100 MB'ı geçirmez, oyuncu da yarısını indirir.
set -euo pipefail
cd "$(dirname "$0")/.."

[ "${1:-}" = hizli ] || tools/kontrol.sh

# Sayfa gölgelendiricileri oyun inerken kurar; onların listesi eskiyse yeniden toplanır.
if [ "$(tools/web_golge.sh damga)" != "$(tools/web_golge.sh damga eldeki)" ]; then
	echo "Gölgelendiriciler değişmiş, listesi yeniden toplanıyor (bir dakika)…"
	tools/web_golge.sh
fi

out=build/web
rm -rf "$out"
mkdir -p "$out"
log="$(mktemp)"
trap 'rm -f "$log"' EXIT
godot --headless --path . --import >/dev/null 2>&1 || true
# Motorun bu dört iletisi her dışa aktarmada çıkar, zararsızdır.
if ! godot --headless --path . --export-release Web "$out/index.html" >"$log" 2>&1 \
	|| grep -E 'ERROR:' "$log" | grep -vqE 'res.is_null|Failed loading resource|p_pass =|expected type: Translation'; then
	echo "Sürüm çıkarılamadı:"
	grep -A2 -E 'ERROR:' "$log" || cat "$log"
	exit 1
fi

cp web/basliklar.js web/isit.js web/golgeler.json.gz assets/sayfa/kapak.jpg assets/fonts/pamuk.ttf "$out/"
rm -f "$out/index.png"
stamp="$(cat "$out/index.pck" "$out/index.wasm" web/isit.js web/golgeler.json.gz | shasum | cut -c1-10)"
for file in index.pck index.wasm; do gzip -9 -n "$out/$file" & done
wait
size=$(( ($(stat -f %z "$out/index.pck.gz") + $(stat -f %z "$out/index.wasm.gz") + 500000) / 1000000 ))
sed -i '' -e "s/@BOYUT@/$size/g" -e "s/@SURUM@/$stamp/g" "$out/index.html"
touch "$out/.nojekyll"

if [ -n "$(find "$out" -size +95M)" ]; then
	echo "GitHub'ın sınırına dayanan dosya var:"
	find "$out" -size +95M
	exit 1
fi
echo "Hazır: $out ($size MB, sürüm $stamp)"
