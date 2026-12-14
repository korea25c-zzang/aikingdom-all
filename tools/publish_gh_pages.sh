#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────
# all.korea24c.com 배포 — gh-pages 브랜치에 '공개 웹 루트 5개 파일'만 올린다.
#
#   index.html · CNAME · robots.txt · .nojekyll · internal/team-vault.json
#
# 왜: GitHub Pages 가 main 브랜치 루트 전체를 서빙하면 tools/·README·internal/README.md
#     까지 인터넷에 열린다(P1, 2026-12-14). Pages 소스를 gh-pages 브랜치로 바꾸면
#     저장소에 그 파일들이 있어도 라이브에서는 404 다.
#
# 쓰는 법:  bash tools/publish_gh_pages.sh          (5개 파일 복사 → 커밋 → 푸시)
#           bash tools/publish_gh_pages.sh --dry    (무엇이 올라갈지만 확인)
#
# 주의: main 을 고친 뒤 이 스크립트를 돌려야 라이브에 반영된다. 5개 외 파일은 지운다.
#       CNAME 은 반드시 남긴다(빠지면 커스텀 도메인이 끊긴다).
# ─────────────────────────────────────────────────────────────
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
BRANCH="gh-pages"
FILES=(index.html CNAME robots.txt .nojekyll internal/team-vault.json)
DRY=0
[ "${1:-}" = "--dry" ] && DRY=1

cd "$ROOT"
# .nojekyll 은 gh-pages 전용 표지라 main 에는 없다(P1 이후 Jekyll exclude 방식) — 없으면 여기서 만든다.
CLEAN_NOJEKYLL=0
if [ ! -f .nojekyll ]; then
  : > "$ROOT/.nojekyll"
  CLEAN_NOJEKYLL=1
  echo "· .nojekyll 이 없어 빈 파일로 만들었습니다(커밋 뒤 지웁니다)"
fi
for f in "${FILES[@]}"; do
  [ -f "$f" ] || { echo "✗ 필수 파일이 없습니다: $f" >&2; exit 1; }
done

WT="$(mktemp -d /tmp/gh-pages-XXXXXX)"
cleanup() { git -C "$ROOT" worktree remove --force "$WT" >/dev/null 2>&1 || rm -rf "$WT"; if [ "${CLEAN_NOJEKYLL:-0}" = "1" ]; then rm -f "$ROOT/.nojekyll"; fi; }
trap cleanup EXIT

git fetch -q origin "$BRANCH" 2>/dev/null || true
if git rev-parse --verify -q "origin/$BRANCH" >/dev/null; then
  git worktree add -q -B "$BRANCH" "$WT" "origin/$BRANCH"
else
  echo "· $BRANCH 브랜치가 아직 없습니다 — 새로 만듭니다(orphan)."
  git worktree add -q --detach "$WT"
  git -C "$WT" checkout -q --orphan "$BRANCH"
  git -C "$WT" rm -rq --cached . >/dev/null 2>&1 || true
fi
git -C "$WT" reset -q

# 작업 트리를 '5개 파일만' 으로 맞춘다(그 밖의 파일은 지운다)
find "$WT" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
mkdir -p "$WT/internal"
for f in "${FILES[@]}"; do
  mkdir -p "$WT/$(dirname "$f")"
  cp "$ROOT/$f" "$WT/$f"
done
echo "── $BRANCH 에 올라갈 파일 ──"
(cd "$WT" && find . -type f ! -path './.git' ! -path './.git/*' | sort | sed 's|^\./|  |')
EXTRA="$(cd "$WT" && find . -type f ! -path './.git' ! -path './.git/*' | sort | grep -vE '^\./(index\.html|CNAME|robots\.txt|\.nojekyll|internal/team-vault\.json)$' || true)"
if [ -n "$EXTRA" ]; then
  echo "✗ 5개 외 파일이 섞였습니다 — 중단: $EXTRA" >&2
  exit 1
fi
[ -f "$WT/CNAME" ] && echo "· CNAME = $(cat "$WT/CNAME")"

if [ "$DRY" = "1" ]; then
  echo "(dry) 푸시하지 않았습니다."
  exit 0
fi

git -C "$WT" add -A
if git -C "$WT" diff --cached --quiet; then
  echo "· 바뀐 내용이 없습니다(이미 최신)."
else
  git -C "$WT" -c user.name="korea25c-zzang" -c user.email="korea25c-zzang@users.noreply.github.com" \
    commit -q -m "deploy: all.korea24c.com 공개 웹 루트 5개 파일 (main $(git -C "$ROOT" rev-parse --short HEAD))"
fi
git -C "$WT" push -q origin "HEAD:$BRANCH"
echo "✓ 푸시 완료 — gh-pages $(git -C "$WT" rev-parse --short HEAD)"
echo "  Pages 빌드 1~2분 뒤 https://all.korea24c.com/ 확인"
