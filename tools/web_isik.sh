#!/bin/zsh
# Tarayıcı sürümünün ışık kaydını yeniler: assets/web/isik_<saat>.res
# Odaların düzeni, pencereler ya da lambalar değişince çalıştır: tools/web_isik.sh [saat …]
# Saatler ikişer ikişer, aynı anda kaydedilir. Pencere açar, odağı almaz.
cd "$(dirname "$0")/.."
saatler=("$@")
(($#saatler)) || saatler=(sabah ogle ikindi aksam yagmur gece)
godot --headless --path . --import > /dev/null 2>&1
isler=()
for ((i = 1; i <= $#saatler; i += 2)); do
	perl -e 'alarm 150; exec @ARGV' godot --path . --script res://tools/web_isik.gd -- ${saatler[@]:$((i - 1)):2} 2>&1 \
		| grep -E "web ışığı|ERROR|SCRIPT" | grep -vE "resources still|did not unpair" &
	isler+=($!)
done
wait $isler
