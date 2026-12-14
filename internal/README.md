# 내부 작업실 금고 (v3.3)

이 폴더에는 **암호문 하나만** 들어 있다. 열쇠말 없이는 아무것도 읽히지 않는다.

| 파일 | 올라가나 | 내용 |
|---|---|---|
| `team-vault.json` | **올라간다(공개)** | AES-256-GCM 암호문. 열쇠말 없이는 열리지 않는다. |
| `team-plain.json` | **절대 올리지 않는다** (`.gitignore`) | 금고 안 원본 — 팀 이름·팀 폴더 이름·드라이브 계정·폴더 ID·예시 대본·내부 문구 |
| `team-plain.partial.json` · `starters.json` | 올리지 않는다 | 위 원본을 만들 때 쓰는 조각 파일 |

## 어떻게 동작하나

1. `https://all.korea24c.com/?mode=team` 을 열면 **잠금 화면**만 나온다(대외 소스에는 내부 문구가 한 줄도 없다).
2. 열쇠말을 넣으면 브라우저 안에서 `PBKDF2-SHA256(310,000회)` → 256bit 키를 만들고, 그 키로 `internal/team-vault.json` 을 푼다.
3. 풀린 내용으로 팀 이름·팀 폴더 ID·부품 창고([부품창고]) 폴더 ID·팀 예시 대본·내부 문구가 **이 화면 메모리에만** 올라온다.
4. `🔒 잠그기` 를 누르면 바로 잠기고 대외 화면으로 돌아간다. 탭을 닫아도 잠긴다(체크하면 그 브라우저에 7일 기억).

- 열쇠말·복호화 결과는 **서버로 보내지 않는다**. GitHub 에는 암호문만 있다.
- URL 파라미터(`?mode=team`)만으로는 아무것도 열리지 않는다 — 열쇠말이 있어야 한다.
- `robots.txt` 는 대외·내부 모두 `Disallow: /`, `meta robots` 도 `noindex, nofollow` 로 같다.

## 열쇠말을 바꾸려면 (C팀)

```bash
cd aikingdom-all
AK_TEAM_PASS='새 열쇠말' python3 tools/make_vault.py          # 금고 다시 만들기
AK_TEAM_PASS='새 열쇠말' python3 tools/make_vault.py --check   # 되풀어 확인
git add internal/team-vault.json && git commit -m "v3.3: 내부 금고 열쇠말 교체" && git push
```

- `internal/team-plain.json` 은 **커밋하지 않는다**(`.gitignore` 에 있음). 백업은 오프라인(드라이브 개인 폴더)에 둔다.
- 열쇠말은 저장소·README·채팅에 적지 않는다. 회장님과 팀에만 구두·전화로 전한다.
- 열쇠말을 잊으면 금고를 다시 만들 수 없다(암호문이라 되돌릴 방법이 없다) → 위 절차로 새로 만든다.

## 웹에 올라가는 파일 (v3.4 부터)

- `internal/README.md`(이 문서)와 `tools/*` 는 **저장소에만** 있다. 라이브(`all.korea24c.com`)에는 5개 파일(`index.html`·`CNAME`·`robots.txt`·`.nojekyll`·`internal/team-vault.json`)만 올라가서 **404** 다.
- 배포는 `gh-pages` 브랜치에 5개 파일만 올리는 **`bash tools/publish_gh_pages.sh`** 로 한다.

## 대외 소스에서 빠진 것 (v3.3)

- 내부 Google 계정 이메일, 팀 드라이브 폴더 ID(`[팀폴더ID_B]`), 부품 창고 폴더 ID(`[부품창고ID]`), 팀 이름(A팀·B팀·C팀·D팀),
  팀 보관실 이름, [내부상황판] 주소, 수석자문 표기, 팀별 예시 대본 — 모두 `team-vault.json` 안에만 있다.
- 대외 `index.html` 은 이제 `data-tk` 자리만 두고, 내부 모드에서 금고를 푼 뒤에 채운다.
