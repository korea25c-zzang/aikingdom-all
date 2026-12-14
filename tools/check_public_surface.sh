#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# 라이브 공개 범위 점검 (P1 안전장치 · 2026-12-14)
#
# 지금 라이브는 `main` + Jekyll(`_config.yml` exclude) 방식이다 —
# '빼기 목록'이라서 새 파일을 만들면 그대로 공개될 수 있다.
# 이 스크립트는 저장소의 파일 중 **공개될 것**을 세어, 허용한 4개 밖에 있으면 알린다.
# (허용: index.html · CNAME · robots.txt · internal/team-vault.json)
#
# 쓰는 법:  bash tools/check_public_surface.sh        (푸시 전에 한 번)
# 종료코드: 0 = 깨끗함, 1 = 공개되면 안 되는 파일이 있음
# ─────────────────────────────────────────────────────────────
set -uo pipefail
cd "$(dirname "$0")/.."

ALLOW='^(index\.html|CNAME|robots\.txt|internal/team-vault\.json)$'
EXC='^(tools/|docs/|README_DEPLOY\.md$|internal/README\.md$|_config\.yml$|.*\.py$|.*/__pycache__/)'

bad=0
while IFS= read -r f; do
  case "$f" in .*) continue ;; esac          # 점(.)으로 시작하는 파일은 Jekyll 이 올리지 않는다
  [[ "$f" =~ $ALLOW ]] && continue
  [[ "$f" =~ $EXC ]] && continue
  echo "⚠ 라이브에 공개됨: $f   → _config.yml exclude 에 추가하거나 gh-pages 배포로 옮기세요"
  bad=1
done < <(git ls-files)

if [ "$bad" = "0" ]; then
  echo "✓ 허용한 4개 외에 공개되는 파일이 없습니다."
else
  echo "→ 정석은 gh-pages 브랜치(5개 파일만) 배포입니다: bash tools/publish_gh_pages.sh"
fi
exit "$bad"
