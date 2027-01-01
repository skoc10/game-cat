#!/bin/bash
# Oyunun tarayıcıda kullandığı bütün gölgelendiricileri toplar: web/golgeler.json.gz
# Kullanım: tools/web_golge.sh          (bir dakika sürer; tools/web_surum.sh gerekince kendisi çağırır)
#           tools/web_golge.sh damga [eldeki]   şimdiki ya da listedeki sürümün damgasını yazar
#
# Oyunun kendi kendine gezen bir kopyası (tools/web_golge/tur.gd) penceresiz Chrome'da oynatılır, motorun
# kurdukları kaydedilir. Sayfa (web/isit.js) bunları oyun inerken kurar; oyunda bir şey ilk göründüğünde takılmaz.
# Ekran kartı turda bir çizimi reddederse betik durur: o eşya oyunda görünmüyor demektir.
# Damga yalnızca gölgelendirici dosyalarına bakar. Yeni bir malzeme ya da ışık eklediysen elle çalıştır.
set -euo pipefail
cd "$(dirname "$0")/.."

list=web/golgeler.json.gz
if [ "${1:-}" = damga ]; then
	if [ "${2:-}" = eldeki ]; then
		[ ! -f "$list" ] || node -p 'JSON.parse(require("zlib").gunzipSync(require("fs").readFileSync(process.argv[1]))).stamp' "$list"
	else
		{
			godot --version
			find game assets -name '*.gdshader' -o -name '*.gdshaderinc' | LC_ALL=C sort | xargs cat
			cat addons/web_surumu/*.gd tools/web_golge/*
		} | shasum | cut -c1-10
	fi
	exit
fi

out="$(mktemp -d)"
trap 'rm -rf "$out"' EXIT
godot --headless --path . --import >/dev/null 2>&1 || true
godot --headless --path . --export-release "Web turu" "$out/index.html" >"$out/kayit.txt" 2>&1 || { cat "$out/kayit.txt"; exit 1; }
node tools/web_golge/topla.mjs "$out" "$list" "$(tools/web_golge.sh damga)"
