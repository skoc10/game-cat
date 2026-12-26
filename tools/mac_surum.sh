#!/bin/bash
# Kontrolleri çalıştırır, sonra Mac sürümünü build/mac/ altına çıkarır.
# Kullanım: tools/mac_surum.sh
set -euo pipefail
cd "$(dirname "$0")/.."

name="Kediyi İçeri Almayın"
binary="KediyiIceriAlmayin"
app="build/mac/$name.app"

tools/kontrol.sh

rm -rf build/mac
mkdir -p build/mac
log="$(mktemp)"
trap 'rm -f "$log"' EXIT
if ! godot --headless --path . --export-release macOS "$app" >"$log" 2>&1 || grep -qE 'ERROR:' "$log"; then
	echo "Sürüm çıkarılamadı:"
	grep -A2 -E 'ERROR:|WARNING:' "$log" || cat "$log"
	exit 1
fi

# macOS, içindeki programın adında Türkçe harf olan uygulamanın imzasını geçersiz sayıyor.
# Bu yüzden Godot imzalamıyor: önce içerideki dosyalar ASCII ada geçiyor, sonra biz imzalıyoruz.
# Oyuncunun gördüğü ad değişmiyor.
mv "$app/Contents/MacOS/$name" "$app/Contents/MacOS/$binary"
mv "$app/Contents/Resources/$name.pck" "$app/Contents/Resources/$binary.pck"
plutil -replace CFBundleExecutable -string "$binary" "$app/Contents/Info.plist"
codesign --force --sign - "$app" 2>/dev/null
codesign --verify --deep --strict "$app"

echo "Hazır: $app ($(du -sh "$app" | cut -f1 | tr -d ' '))"
