#!/bin/zsh
# Tanıtım videosunu Türkçe ve İngilizce kurar, docs/tanitim klasörüne yazar.
# Çekimler önce tools/fragman/cek.sh ile kaydedilmiş olmalı.
#
# Kullanım: tools/fragman/kur.sh [tr|en]
set -e
cd "$(dirname "$0")/../.."
KOK=$PWD
[ -f build/fragman/kadraj.txt ] || { echo "Önce tools/fragman/cek.sh çalıştırılmalı."; exit 1; }
perl -e 'alarm 90; exec @ARGV' godot --path . --windowed --resolution 320x180 --script res://tools/fragman/yazilar.gd \
    -- $KOK/build/fragman/yazi 2>&1 | grep -E "SIĞMIYOR|SCRIPT ERROR|hazır"
mkdir -p docs/tanitim
diller=(${1:-tr en}); [ $# -eq 0 ] && diller=(tr en)
isler=()
for dil in $diller; do
  blender -b --factory-startup --python tools/fragman/kurgu.py -- $dil $KOK/docs/tanitim/fragman-$dil.mp4 > build/fragman/kurgu_$dil.log 2>&1 &
  isler+=($!)
done
sonuc=0
for is in $isler; do wait $is || sonuc=1; done
for dil in $diller; do
  grep -E "SÜRE|KISA|Error|Traceback" build/fragman/kurgu_$dil.log || true
  ls -la docs/tanitim/fragman-$dil.mp4 | awk '{printf "%s  %.1f MB\n", $NF, $5/1048576}'
done
exit $sonuc
