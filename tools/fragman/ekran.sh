#!/bin/zsh
# Tanıtım sayfasının ekran görüntülerini docs/tanitim/ekran/ altına yeniden çeker. Pencereler arkada açılır, odağı almaz.
# Kullanım: tools/fragman/ekran.sh [ad…]   (adlar ekran.gd'deki işlevlerdir; verilmezse hepsi)
set -e
cd "${0:A:h}/../.."
out="$PWD/docs/tanitim/ekran"
both=(arkadas saat kapi gorevler takimlar findik_dolabi)
one=(fincan kedi_odasi kovala un lav sahne kopuk tuy dolap kucak findik tirman)
shots=("$@")
(( $# )) || shots=($both $one)
# Aynı anda iki pencere; daha çoğu ekran kartını doldurur.
running=0
for name in $shots; do
	languages=(tr)
	(( ${both[(Ie)$name]} )) && languages=(tr en)
	for language in $languages; do
		perl -e 'alarm 120; exec @ARGV' godot --path . --windowed --resolution 1920x1080 --fixed-fps 60 --disable-vsync --script res://tools/fragman/ekran.gd -- "$out" $language $name 2>&1 | grep -E "^RESİM|SCRIPT|Invalid" &
		running=$((running + 1))
		if (( running == 2 )); then wait; running=0; fi
	done
done
wait
