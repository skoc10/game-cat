#!/bin/bash
# build/web/ içindeki sürümü GitHub Pages'te yayınlar ya da oyunu yayından kaldırır.
# Kullanım: tools/web_yayin.sh          yayınla (önce tools/web_surum.sh)
#           tools/web_yayin.sh kaldir   sayfayı kapat, dalını sil
#
# Sayfa gh-pages dalından sunulur. Dal her yayında tek kayıtla baştan yazılır; eski sürümler repoyu şişirmez.
set -euo pipefail
cd "$(dirname "$0")/.."

branch=gh-pages
pages="repos/{owner}/{repo}/pages"

if [ "${1:-}" = kaldir ]; then
	gh api -X DELETE "$pages" --silent || echo "Sayfa zaten kapalı."
	git push origin --delete "$branch"
	echo "Oyun yayından kaldırıldı."
	exit
fi

out=build/web
[ -f "$out/index.pck.gz" ] || { echo "Önce tools/web_surum.sh"; exit 1; }
version="$(sed -n 's/^config\/version="\(.*\)"/\1/p' project.godot)"
stamp="$(sed -n 's/.*isit\.js?\([0-9a-f]*\).*/\1/p' "$out/index.html" | head -1)"

# Repo herkese açık: kayıt, git ayarındaki e-postayla değil reponun son kaydındaki kimlikle yazılır.
export GIT_AUTHOR_NAME="$(git log -1 --format=%an)" GIT_AUTHOR_EMAIL="$(git log -1 --format=%ae)"
export GIT_COMMITTER_NAME="$GIT_AUTHOR_NAME" GIT_COMMITTER_EMAIL="$GIT_AUTHOR_EMAIL"
index="$(mktemp -d)"
trap 'rm -rf "$index"' EXIT
# Dosyalar LFS'e girmeden olduğu gibi eklenir; GitHub Pages LFS'teki dosyayı sunamaz.
GIT_INDEX_FILE="$index/index" git --work-tree="$out" add --all --force .
tree="$(GIT_INDEX_FILE="$index/index" git write-tree)"
commit="$(git commit-tree "$tree" -m "Oyunun $version sürümü, tarayıcı için ($stamp)")"
git push --force origin "$commit:refs/heads/$branch"

gh api "$pages" --silent 2>/dev/null || gh api -X POST "$pages" -f "source[branch]=$branch" -f "source[path]=/" --silent
url="$(gh api "$pages" --jq .html_url)"
echo "Gönderildi, sayfanın yenilenmesi bekleniyor: $url"
for i in {1..40}; do
	if curl -fsS "$url?$RANDOM" 2>/dev/null | grep -q "$stamp"; then
		echo "Yayında: $url (sürüm $stamp)"
		exit
	fi
	sleep 10
done
echo "Sayfa henüz yenilenmedi. Durumu: gh api $pages/builds/latest"
exit 1
