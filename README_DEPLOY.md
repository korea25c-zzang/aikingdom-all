# Ai KingDom 올인원 스튜디오 — All Korea 24 (`all.korea24c.com`)

- 사이트: **https://all.korea24c.com/** (임시 주소 https://korea25c-zzang.github.io/aikingdom-all/)
- 저장소: `korea25c-zzang/aikingdom-all` (Public) · GitHub Pages `main` / `(root)`
- 담당: B.기획실 (Ai기획실장) · 수석자문 : "Muse AI 몽실이"

## 현재 버전 — v1.2 (2026-12-11)

**2단계 이미지에 Google 드라이브(Picker) 사진 가져오기**를 붙였다. v1.1의 타입캐스트 성우·제미나이 대본,
v1.0의 6단계 화면·480p/1080p 저장·Web Audio 믹싱·1단계 텍스트·3~6단계는 **그대로** 두고 2단계만 넓혔다.

### 드라이브 가져오기 (v1.2)
- 2단계 이미지의 **5개 장면 각각**에 `드라이브에서 가져오기` 버튼. 기존 `사진 올리기`·`다시 만들기`·`사진 빼기`는 그대로.
- 누르면 그때 처음으로 GIS(`accounts.google.com/gsi/client`)·`gapi`(`apis.google.com/js/api.js`)를 **지연 로드**한다.
  버튼을 누르기 전에는 외부 요청 0건(첫 화면 실측).
- Google Identity Services 로 **OAuth 토큰**을 받아 `Google Picker` 를 띄운다.
  - `DocsView(ViewId.DOCS_IMAGES)` + `setMimeTypes('image/jpeg,image/png,image/webp')` → JPG·PNG·WebP 만
  - `Feature.MULTISELECT_ENABLED` + `setMaxItems(5)` → 한 번에 **최대 5장**
  - 1장은 누른 장면에, 여러 장은 **누른 장면부터 차례대로** 최대 5장면까지 채운다(남는 장면이 없으면 남은 장은 안내만).
- 고른 파일은 `GET https://www.googleapis.com/drive/v3/files/{id}?alt=media` (`Authorization: Bearer …`) → `Blob` →
  `URL.createObjectURL` → `Image` 로 받아 **그 자리에서 미리보기 캔버스·썸네일**에 바로 반영한다. (서버 없음, 파일은 저장 안 함)
- 문구는 지시서 그대로: `드라이브에서 가져오는 중…` · `드라이브 로그인이 필요합니다. 다시 로그인해주세요` ·
  `이미지를 가져오지 못했습니다. 다시 눌러주세요` · `인터넷 연결을 확인해주세요`.
- 2단계 패널에 **“드라이브 폴더를 4팀과 공유해주세요”** 안내와, 각자 본인 계정 권한으로만 가져온다는 설명을 넣었다.

### 키·토큰을 다루는 방식 (보안)
| 항목 | 방식 |
|---|---|
| OAuth Client ID / App ID | 공개 식별자라 상수로 둔다 (`…apps.googleusercontent.com`, `983819199556`) |
| Client Secret | **소스·로그·커밋 0바이트** (쓰지 않음) |
| access_token | JS 메모리(`DRIVE.token`)에만. `localStorage`/`sessionStorage` 저장 **0**, 만료(1시간) 시 다시 로그인 |
| 요청 범위 | 정확히 2개 — `drive.readonly`, `drive.file` |
| Picker 개발자 키(선택) | `🔑 API 키` 모달의 `Google Picker API 키(선택)` → 이 기기 `localStorage.google_picker_api_key` 에만. 값이 있을 때만 `setDeveloperKey` |

- 실제 Google 스크립트로 확인: `gapi`·`google.picker` 로드 OK, **개발자 키 없이도 Picker 창이 열린다**(`docs.google.com/picker…` iframe).
  다만 유효 토큰 없이는 목록을 볼 수 없어, 개발자 키 없이 목록이 뜨는지는 실제 Google 로그인으로만 확인된다.
  Google 공식 문서(2026-09)는 `setDeveloperKey` 를 표준 예제에 두고, 사이트 제한 키라면 `https://docs.google.com/*` 도 허용하라고 안내한다.

### 1단계 — AI 대본·5장면 (Gemini)
- `✨ 대본·5장면 만들기`: 주제(+초안·덧붙일 요청)로 40~60초 5장면의 **나레이션·화면 자막·추천 분위기**,
  제목·가격·한 줄 문구를 만들어 1단계 칸과 장면 카드에 바로 채운다. 길이는 나레이션 글자 수 비례로 6~14초씩 배분.
- **모델 자동 선택**: 지시서의 `gemini-2.5-flash`는 2026-12 현재 *"신규 사용자에게 제공되지 않음(404)"* 이라
  `gemini-3.5-flash`로 자동 대체된다. 성공한 모델은 브라우저에 기억하고, 404/503이면 다음 후보로 넘어간다.
  (후보: 2.5-flash → 3.5-flash → 3.5-flash-lite → 3.8-flash → flash-latest → flash-lite-latest)
- 3.x 계열은 thinking 토큰이 출력 한도를 잡아먹어 JSON이 잘리므로 출력 한도를 8,192로 두고, 잘리면 16,384로 한 번 더 시도한다.
- AI가 만든 초안에는 "사실·말투를 확인하고 고치세요"를 붙인다 — 생성 연출로 사실을 꾸미지 않는다.

### 4단계 — 타입캐스트 성우 (실제 음성)
| 기능 | 구현 |
|---|---|
| 보이스 목록 | `GET /v3/voices` 실제 호출 → **642명**(한국어 이름·성별·연령·용도·샘플 URL) |
| 필터·검색 | 용도(전체/쇼츠·릴스/광고/나레이션·다큐/오디오북) · 성별 · 이름 검색(예: 오미자) |
| 자주 쓰는 성우 | **오미자**(`tc_6059db64e2d12a32cce1b0c7`)를 ★로 목록 맨 위 고정 |
| 샘플 | 보이스별 공식 `preview_url` 재생 (누를 때만 요청) |
| 모델·감정·속도 | SSFM 3.0(기본)/3.1/2.1 · 보이스가 지원하는 감정 7종 · 0.80~1.30배(`audio_tempo`) |
| 예상 크레딧 | 장면 나레이션 글자 수(공백 제외) = 크레딧, 무료 15,000/월 기준 표시 |
| 음성 생성 | 장면마다 `POST /v1/text-to-speech`(WAV 44.1kHz) → 5장면을 **하나의 성우 트랙**으로 이어 붙여 **오디오 믹서(성우 트랙)에 자동 연결** |
| 길이·자막 | 생성된 실제 음성 길이 + 0.25초로 **장면 길이를 다시 배분** → 미리보기·녹화·**SRT 자막 타이밍**이 음성과 일치 |
| 미리듣기 | 합친 트랙을 WAV Blob으로 `<audio>` 재생 + **WAV 내려받기** |
| 실패 처리 | 401/402/422/404는 즉시 중단, 네트워크는 1회 재시도. 중간 실패 시 트랙에 넣지 않고 "N장면까지 생성·약 N크레딧 사용"을 사실대로 알림 |
| 대본 변경 | 음성을 지우지 않고 `대본이 바뀌었습니다 — 성우 음성 다시 만들기`로 표시 |

> 무료 플랜으로 만든 음성은 **출처 표기가 필요하고 상업적 이용이 제한**된다(타입캐스트 약관). 화면에도 이 문장을 넣었다.

### 2단계 — 이미지 (내 사진 · 드라이브 · 무드 카드)
- 기존 "내 사진 올리기 + 무드 카드" 유지. 장면마다 **사진 생성 프롬프트**를 펼쳐 복사하고,
  제미나이 앱·나노바나나에서 만든 이미지를 그대로 올리라고 안내만 다듬었다.
- 장면 카드에 AI가 고른 **추천 분위기** 한 줄을 표시.
- v1.2에서 **드라이브에서 가져오기**(위 참조)를 추가했다. AI 이미지 생성 API는 여전히 붙이지 않았다(나노바나나 유료 API 보류).

### 버전·보안 유지
- `v1.2` 표기(헤더·푸터), `robots.txt`(Disallow: /) + `meta robots noindex` **그대로**.
- 외부 라이브러리 0개. 외부 요청은 **키를 넣고 API를 쓸 때**와 **드라이브 버튼을 누를 때**만 나간다.

## 파일

| 파일 | 설명 |
|---|---|
| `index.html` | v1.2 한 장 (외부 라이브러리 0, 키 0) |
| `robots.txt` | `User-agent: *` / `Disallow: /` — 정식 공개 전 검색 차단 |
| `CNAME` | `all.korea24c.com` |
| `.nojekyll` | Jekyll 처리 생략 |

## 배포 기록

- **2026-12-11 14:29** 저장소 생성 → `main` 푸시(`f40a4a0`) → Pages(`main`/`(root)`) 활성화 → `https://korea25c-zzang.github.io/aikingdom-all/` **200**.
- **2026-12-11 14:3x** DNS `CNAME all → korea25c-zzang.github.io` 전파 확인 → `CNAME` 커밋(`6fbd42e`) → Pages Custom domain `all.korea24c.com` · Let's Encrypt 인증서(2026-12-11 ~ 2027-03-11) · Enforce HTTPS.
- **v0.1.1 / v0.1.2** 머리 브랜드 표기 정리 · 폰에서 머리 고정 해제 · A.총괄실 모바일 UX 권장 5건 반영.
- **2026-12-11 v1.0** 올인원 1단계 구현. 로컬 검증 `evidence/all_v1_0_20261211/verify.py` **27/27 통과**.
- **2026-12-11 v1.1** 타입캐스트 성우·제미나이 연결. 로컬 검증 `evidence/all_v1_1_20261211/verify.py` **37/37 통과**
  (PC 1440×900 · 모바일 390×844 · 키 없음/키 있음 두 상태 · 실제 보이스 642명 로드 · 오미자 WAV 생성·믹서 연결·SRT 재배분 ·
  Gemini 5장면 생성 · 키 0노출 · 외부 요청은 두 API뿐 · 콘솔 에러 0). 라이브 MD5 `3f998e4b91b797a7ce154cc3cca6ae45`(173,583B) 일치.
  라이브 오리진 실제 API 왕복과 **353자 대본 → 성우 44.2초·트랙 45.7초·SRT 5큐**까지 실측했다.
- **2026-12-11 16:25 v1.2** 2단계 이미지에 **구글 드라이브(Picker)** 가져오기. 커밋 `bdef699`(기능) · `daf1702`(기록).
  로컬 검증 `evidence/all_v1_2_20261211/verify.py` **44/44 통과** (PC 1440×900 · 모바일 390×844 · 5장면×3버튼 · 공유 안내 ·
  1장/5장 다중선택 · 4장면에서 3장 선택 시 2장만 · 필수 문구 4종 · 401·500·스크립트 실패 · 토큰 저장 0 · 5장면 각각 · 기존 업로드/다시 만들기 · 회귀 0).
  실제 Google 스크립트 probe(`probe/probe.json`): `gapi`·`google.picker` 로드·**개발자 키 없이 Picker 창 열림** 확인.
  토큰 요청을 클릭과 같은 작업에서 보내도록 다듬은 뒤(팝업 차단 완화) 재검증 **44/44**.
  라이브 MD5 `a9c9d8ca4475c3fc8a21c58939c8d887`(193,617B) 일치 · 라이브 점검 **6/6** (외부 요청 0 · 콘솔 에러 0 · robots 유지).

## 다음 할 일

- 회장님이 실제 Google 계정으로 **드라이브 버튼 1회 실사용 확인** — Picker 목록이 뜨는지, 개발자 키가 필요한지.
  필요하면 `🔑 API 키` → Google Picker API 키(선택)에 Cloud API 키를 넣는다(사이트 제한 시 `docs.google.com/*` 포함).
- 2단계(AI 이미지·영상 생성, 서버 API, 프로젝트 자동 저장)는 회장님 지시 대기.
- 이미지 생성은 나노바나나 유료 API 보류 — 재개 시 이 화면의 2단계에 붙인다.
- 정식 공개 시 `robots.txt` 삭제 + `meta robots` noindex 해제.

## 원본(작업 폴더)

`/workspace/ai_kingdom/all_site/` — 이 저장소와 바이트 동일하게 유지한다.
