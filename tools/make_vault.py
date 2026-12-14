#!/usr/bin/env python3
"""v3.3 — 내부 금고(internal/team-vault.json) 만들기.

· 입력: internal/team-plain.json (내부 정보 원본 — **저장소에 올리지 않는다**, .gitignore)
· 출력: internal/team-vault.json  (AES-256-GCM 암호문 · 공개 저장소에 올라가도 읽히지 않는다)
· 열쇠: PBKDF2-SHA256 310,000회 → 256bit

사용:
  AK_TEAM_PASS='...' python3 tools/make_vault.py
  AK_TEAM_PASS='...' python3 tools/make_vault.py --check   (되풀어 확인)
"""
import base64, json, os, sys
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PLAIN = os.path.join(ROOT, "internal", "team-plain.json")
OUT = os.path.join(ROOT, "internal", "team-vault.json")
ITER = 310000


def derive(passphrase: str, salt: bytes) -> bytes:
    kdf = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=ITER)
    return kdf.derive(passphrase.encode("utf-8"))


def main():
    pw = os.environ.get("AK_TEAM_PASS", "")
    if not pw:
        raise SystemExit("AK_TEAM_PASS 환경변수에 열쇠말을 넣어 주세요.")
    if "--check" in sys.argv:
        blob = json.load(open(OUT, encoding="utf-8"))
        key = derive(pw, base64.b64decode(blob["s"]))
        plain = AESGCM(key).decrypt(base64.b64decode(blob["n"]), base64.b64decode(blob["c"]), None)
        d = json.loads(plain.decode("utf-8"))
        print("OK — teams:", list(d.get("teams", {})), "html:", len(d.get("html", {})), "warehouse:", d.get("warehouse", {}).get("name"))
        return
    data = json.load(open(PLAIN, encoding="utf-8"))
    raw = json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    salt, nonce = os.urandom(16), os.urandom(12)
    ct = AESGCM(derive(pw, salt)).encrypt(nonce, raw, None)
    b = lambda x: base64.b64encode(x).decode("ascii")
    out = {"v": 3, "i": ITER, "s": b(salt), "n": b(nonce), "c": b(ct), "at": "v3.3"}
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    print("written", OUT, os.path.getsize(OUT), "bytes · plain", len(raw), "bytes")


if __name__ == "__main__":
    main()
