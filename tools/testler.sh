#!/bin/zsh
# Testleri parçalara bölüp aynı anda koşar; yalnız hataları ve toplamı yazar.
# Kullanım: tools/testler.sh [test_missions_mutfak] [parça sayısı]
cd "${0:A:h}/.." || exit 1
only="${1:-}"
parts="${2:-5}"
out="$(mktemp -d)"
# Yeni bir sınıf ya da varlık eklendiyse Godot önce projeyi tarar.
cache=.godot/global_script_class_cache.cfg
if [[ ! -f $cache || -n "$(find game tests assets \( -name '*.gd' -o -name '*.glb' -o -name '*.png' -o -name '*.wav' -o -name '*.csv' \) -newer $cache -print -quit)" ]]; then
	godot --headless --path . --import > "$out/import.txt" 2>&1
	grep -E "ERROR|Parse" "$out/import.txt" | sort -u | head -12
	touch $cache
fi
for i in {1..$parts}; do
	godot --headless --fixed-fps 120 --path . --script res://tests/run_tests.gd -- ${only:+"$only"} "$i/$parts" > "$out/$i.txt" 2>&1 &
done
wait
total=0; failed=0
for i in {1..$parts}; do
	grep -vE "^Godot|^$|OpenGL|Metal|backtrace|\[[0-9]+\]|^ +at:|^  tamam|^[0-9]+ test, |leaked at exit" "$out/$i.txt" | cut -c1-300 | awk '!seen[$0]++' | head -40
	line="$(grep -E "^[0-9]+ test, " "$out/$i.txt")"
	if [[ -z "$line" ]]; then
		echo "  HATA  $i. parça yarıda kaldı"; tail -5 "$out/$i.txt"
		failed=$((failed + 1))
		continue
	fi
	total=$((total + ${line%% *})); rest="${line#*, }"; failed=$((failed + ${rest%% *}))
done
rm -r "$out"
echo "$total test, $failed hata"
[[ $failed -eq 0 ]]
