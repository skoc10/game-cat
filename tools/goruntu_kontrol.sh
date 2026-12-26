#!/bin/zsh
# Odaların görünümünü saklanan örneklerle karşılaştırır. Birkaç saniye küçük bir pencere açar, odağı almaz.
#   tools/goruntu_kontrol.sh          karşılaştır
#   tools/goruntu_kontrol.sh yenile   örnekleri yenile
set -e
cd "$(dirname "$0")/.."
godot --headless --path . --import > /dev/null 2>&1
perl -e 'alarm 90; exec @ARGV' godot --path . --fixed-fps 60 --script res://tests/goruntu_kontrol.gd -- "$@" 2>&1 | grep -E "^  |oda görüntüsü|SCRIPT|ERROR" | grep -v "   at:\|resources still"
exit ${pipestatus[1]}
