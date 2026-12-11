# Ai KingDom 올인원 스튜디오 — All Korea 24 (`all.korea24c.com`)

- 사이트: **https://all.korea24c.com/** (임시 주소 https://korea25c-zzang.github.io/aikingdom-all/)
- 저장소: `korea25c-zzang/aikingdom-all` (Public) · GitHub Pages `main` / `(root)`
- 담당: B.기획실 (Ai기획실장) · 수석자문 : "Muse AI 몽실이"

## 현재 버전 — v0.1.2 (2026-12-11)

1단계 **구축 준비** 뼈대 랜딩 페이지.

- 다크 톤(#12161F) + 골드 버튼(#FACC15) — `studio.korea24c.com` 포털과 같은 디자인 토큰
- 상단 수석자문 표기 `수석자문 : "Muse AI 몽실이"` (헤더·푸터)
- 왼쪽 **6단계 메뉴 뼈대**: ① 구축 준비(활성) ② 이미지·포맷 ③ 대본·반전 카피 ④ 음성·음악 ⑤ 영상 조립 ⑥ 글로벌 배포 — 2~6단계는 준비 중(비활성)
- 1단계 안내 체크리스트(완료 4 · 남은 2) + 6단계 로드맵 + `studio.korea24c.com` 포털 돌아가기 버튼 2곳
- 모바일 900px 이하: 메뉴가 가로 스크롤 칩으로 전환 · 버튼 48px 이상

## 파일

| 파일 | 설명 |
|---|---|
| `index.html` | 랜딩 1장 (외부 라이브러리·외부 통신 0) |
| `robots.txt` | `User-agent: *` / `Disallow: /` — 정식 공개 전 검색 차단 |
| `CNAME` | `all.korea24c.com` |
| `.nojekyll` | Jekyll 처리 생략 |

## 배포 기록

- **2026-12-11 14:29** 저장소 생성 → `main` 푸시(`f40a4a0`) → Pages(`main`/`(root)`) 활성화 → `https://korea25c-zzang.github.io/aikingdom-all/` **200**(22,820B).
- **2026-12-11 14:3x** DNS `CNAME all → korea25c-zzang.github.io`(WordPress.com, TTL 3600, A.총괄실 등록) Cloudflare·Google DoH 전파 확인 → `CNAME` 커밋(`6fbd42e`) 푸시 → Pages Custom domain `all.korea24c.com` 자동 설정 · `http://all.korea24c.com/` **200**.
- **2026-12-11 14:31** Let's Encrypt 인증서 발급(`CN=all.korea24c.com`, 2026-12-11 ~ 2027-03-11) → Pages **Enforce HTTPS** 체크(14:3x) → `http://` → **301 → https**. `https://all.korea24c.com/` **200**(22,8xx B, 내려받은 사본 md5 = 로컬 `index.html` 일치) · `/robots.txt` **200** · GitHub Pages IP 4개 중 1개는 인증서 전파 중(시간이 지나면 동일).
- **v0.1.1 / v0.1.2** 머리 브랜드 표기 정리(올인원 금색 인라인) · `.topin` 좌우 여백 복원 · 폰에서 머리 고정 해제 · `em` → `span` 렌더링 정리.
- 검증: `ai_kingdom/evidence/all_v0_1_20261211/verify.py` **18/18 통과**(PC 1440·모바일 390·robots) · 스크린샷 `shots/`.

## 다음 할 일

- 2단계(이미지·포맷 or 9:16 포스터) 착수 여부는 회장님 지시 대기.
- 정식 공개 시 `robots.txt` 삭제 + `meta robots` noindex 해제.

## 원본(작업 폴더)

`/workspace/ai_kingdom/all_site/` — 이 저장소와 바이트 동일하게 유지한다.
