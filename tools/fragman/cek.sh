#!/bin/zsh
# Tanıtım videosunun çekimlerini oyunun içinden 1920x1080, saniyede 60 kare kaydeder.
#
# Kullanım:
#   tools/fragman/cek.sh                 bütün çekimler
#   tools/fragman/cek.sh fincan tuy      yalnızca bu çekimler
#
# Filmler build/fragman klasörüne yazılır (depoya girmez), kullanılacak kareler kadraj.txt dosyasına.
# Yazı görünen çekimler (saatin ekranı dahil) iki dilde ayrı kaydedilir. Pencereler açılır ama odağı ve fareyi almaz.
set -e
cd "$(dirname "$0")/../.."
KOK=$PWD
CIKTI=$KOK/build/fragman
mkdir -p $CIKTI
HEPSI=(yagmur sabah fincan vazolar tencere un kopuk tuy gorev lav bowling kovala sepet dolap lokma kucak kapi ad)
YAZILI=(vazolar tuy gorev kapi ad)
[ $# -gt 0 ] && HEPSI=("$@")

godot --headless --path . --import > /dev/null 2>&1

cek() {
  local ad=$1 dil=$2 dosya=$3
  rm -f $CIKTI/$dosya.avi
  DIL=$dil perl -e 'alarm 280; exec @ARGV' godot --path . --windowed --resolution 1920x1080 --fixed-fps 60 \
      --write-movie $CIKTI/$dosya.avi --script res://tools/fragman/cekim.gd -- $ad > $CIKTI/$dosya.log 2>&1 || true
  local satir=$(grep '^KADRAJ' $CIKTI/$dosya.log | tail -1)
  if [ -z "$satir" ] || grep -q 'SCRIPT ERROR' $CIKTI/$dosya.log; then
    echo "OLMADI  $dosya (build/fragman/$dosya.log)"; return 0
  fi
  echo "${satir/KADRAJ $ad/$dosya}" > $CIKTI/$dosya.kadraj
  echo "tamam   $dosya  $(du -h $CIKTI/$dosya.avi | cut -f1)"
}

# Aynı anda iki kayıt: ekran kartı daha fazlasında hızlanmaz, makine de rahat kalır.
AYNI_ANDA=2
isler=()
yer_ac() {
  local calisan p
  while true; do
    calisan=()
    for p in $isler; do kill -0 $p 2>/dev/null && calisan+=($p); done
    isler=($calisan)
    (( $#isler < AYNI_ANDA )) && return 0
    sleep 0.3
  done
}

for ad in $HEPSI; do
  if (( ${YAZILI[(Ie)$ad]} )); then
    yer_ac; cek $ad tr ${ad}_tr & isler+=($!)
    yer_ac; cek $ad en ${ad}_en & isler+=($!)
  else
    yer_ac; cek $ad tr $ad & isler+=($!)
  fi
done
wait
cat $CIKTI/*.kadraj > $CIKTI/kadraj.txt
