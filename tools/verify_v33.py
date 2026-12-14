#!/usr/bin/env python3
"""v3.3/v3.4 로컬 브라우저 검증 (Playwright · headless Chromium).

· 대외 기본 모드(/): 내부 계정·폴더 ID·팀 이름 0건, 콘솔 에러 0, 5개국어, 비율 전환, 레고 조립
· 내부 모드(/?mode=team): 잠금 화면 → 틀린 열쇠말 거부 → 열쇠말로 금고 해제 → 팀 화면

열쇠말·금지어는 이 파일에 두지 않는다(이 파일은 공개 저장소에 올라간다).
  열쇠말 : 환경변수 AK_TEAM_PASS (없으면 내부 모드 검증만 건너뛴다)
  금지어 : internal/verify-forbid.json (로컬 전용 · .gitignore · 없으면 대외 누출 검사만 건너뛴다)

사용:
  AK_TEAM_PASS='...' python3 tools/verify_v33.py
"""
import http.server, json, os, socketserver, sys, threading, time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, ".verify")
PORT = int(os.environ.get("VPORT", "0")) or 0
PASS = os.environ.get("AK_TEAM_PASS", "")          # 기본값 없음 — 없으면 내부 모드 검증 생략
FORBID_FILE = os.path.join(ROOT, "internal", "verify-forbid.json")


def load_forbid():
    """검사용 금지어 목록 — 저장소에 값이 남지 않도록 로컬 파일에서만 읽는다."""
    if not os.path.exists(FORBID_FILE):
        return None
    with open(FORBID_FILE, encoding="utf-8") as f:
        return [t for t in json.load(f) if t]


class Quiet(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass


def serve():
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    httpd = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), Quiet)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main():
    global PORT
    os.makedirs(OUT, exist_ok=True)
    PORT = serve().server_address[1]
    from playwright.sync_api import sync_playwright

    forbid = load_forbid()
    src = open(os.path.join(ROOT, "index.html"), encoding="utf-8").read()
    result = {"forbid_terms": "skipped (internal/verify-forbid.json 없음)" if forbid is None else len(forbid)}
    result["source_leaks"] = "skipped" if forbid is None else {w: src.count(w) for w in forbid if w in src}

    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required"])

        # ── 1. 대외 모드 ──
        pg = b.new_page(viewport={"width": 1280, "height": 900})
        errs, warns = [], []
        pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
        pg.goto("http://127.0.0.1:%d/" % PORT, wait_until="load")
        pg.wait_for_timeout(1200)
        pub = pg.evaluate("""() => {
          const v = window.AK_ALL ? window.AK_ALL.v32() : null;
          const v33 = window.AK_ALL ? window.AK_ALL.v33() : null;
          return {v32: v, v33: v33, text: document.body.innerText};
        }""")
        verdict = pub["v32"] or {}
        result["public"] = {
            "forbidden_found": (verdict.get("forbidden") or {}).get("found"),
            "fonts_below12": (verdict.get("fonts") or {}).get("below12"),
            "overflowX": verdict.get("overflowX"),
            "returned_leaks": "skipped" if forbid is None else [w for w in forbid if w in pub["text"]],
            "v33": pub["v33"],
            "console_errors": errs[:6],
        }
        # 5개국어
        langs = pg.evaluate("() => (window.AK_ALL.v32Pkg()||[]).map(x => x.lang || x.code)")
        result["public"]["langs"] = langs
        # 3단계로 이동 후 비율 전환
        pg.evaluate("() => window.AK_ALL.goStep(3)")
        pg.wait_for_timeout(300)
        ratio = []
        for v in ("16:9", "1:1", "9:16"):
            pg.click('#ratioSeg button[data-ratio="%s"]' % v)
            pg.wait_for_timeout(350)
            ratio.append(pg.evaluate("() => ({r: document.documentElement.getAttribute('data-ratio'), ch: (document.querySelector('#pkgChannel')||{}).value, st: [stage.width, stage.height]})"))
        result["public"]["ratio"] = ratio
        # 레고: 블록 추가 + 테스트 컷 2개 + 트리밍/음소거/순서/자막
        lego_steps = []
        pg.click("#legoAddBtn")
        pg.wait_for_timeout(200)
        pg.evaluate("() => window.AK_ALL.v33SetClip(6, '수영구_광안리_겨울밤_6s_916_C.webm')")
        pg.wait_for_timeout(1500)
        pg.evaluate("() => window.AK_ALL.v33SetClip(4, '수영구_민락_노을_4s_916_B.webm')")
        pg.wait_for_timeout(1500)
        lego_steps.append(pg.evaluate("() => window.AK_ALL.v33()"))
        rng = pg.evaluate("() => window.AK_ALL.v33Range(0, 1.0, 5.0)")
        mute = pg.evaluate("() => window.AK_ALL.v33Mute(1)")
        pg.evaluate("() => window.AK_ALL.v33Fill()")
        pg.wait_for_timeout(300)
        moved = pg.evaluate("() => { window.AK_ALL.v33Move(1, -1); return window.AK_ALL.v33(); }")
        lego_steps.append({"range": rng, "mute": mute, "after_move": moved})
        pg.screenshot(path=os.path.join(OUT, "01-public-step3-lego.png"), full_page=False)
        # 캔버스에 실제 영상 프레임이 그려졌는지(색 변화)
        hash1 = pg.evaluate("() => window.AK_ALL.visualHash()")
        pg.click("#playBtn")
        pg.wait_for_timeout(1600)
        hash2 = pg.evaluate("() => window.AK_ALL.visualHash()")
        pg.evaluate("() => window.AK_ALL.stop()")
        pg.screenshot(path=os.path.join(OUT, "02-public-play.png"))
        result["public"]["lego"] = lego_steps
        result["public"]["canvas_moves"] = {"h1": hash1, "h2": hash2, "changed": hash1 != hash2}
        pg.close()

        # ── 2. 내부 모드 ──
        tg = b.new_page(viewport={"width": 1280, "height": 900})
        terr = []
        tg.on("console", lambda m: terr.append(m.text) if m.type == "error" else None)
        tg.on("pageerror", lambda e: terr.append("pageerror: " + str(e)))
        tg.goto("http://127.0.0.1:%d/?mode=team" % PORT, wait_until="load")
        tg.wait_for_timeout(1200)
        gate = tg.evaluate("""() => ({
          gateVisible: !!(document.querySelector('#teamGate') && !document.querySelector('#teamGate').hidden),
          locked: document.body.classList.contains('team-locked'),
          bodyVisible: !!document.querySelector('header.top') && document.querySelector('header.top').offsetHeight > 0,
          text: document.querySelector('#teamGate') ? document.querySelector('#teamGate').innerText.slice(0, 120) : ''
        })""")
        tg.screenshot(path=os.path.join(OUT, "03-team-gate.png"))
        # 틀린 열쇠말
        tg.fill("#tgPass", "wrong-pass")
        tg.click("#tgOpen")
        tg.wait_for_timeout(1500)
        wrong = tg.evaluate("() => ({stat: document.querySelector('#tgStat').textContent, locked: document.body.classList.contains('team-locked')})")
        result["team"] = {"gate": gate, "wrong": wrong, "console_errors": terr[:6]}
        if PASS:
            # 맞는 열쇠말(환경변수)
            tg.fill("#tgPass", PASS)
            tg.click("#tgOpen")
            tg.wait_for_timeout(2500)
            result["team"]["opened"] = tg.evaluate("""() => {
              const v = window.AK_ALL ? window.AK_ALL.v33() : null;
              const v32 = window.AK_ALL ? window.AK_ALL.v32() : null;
              return {v33: v, forbidden: v32 ? v32.forbidden : null,
                      teamHead: (document.querySelector('#assignTop')||{}).textContent,
                      lockBtn: !!(document.querySelector('#lockBtn') && document.querySelector('#lockBtn').offsetHeight > 0)};
            }""")
            tg.evaluate("() => window.AK_ALL.goStep(3)")
            tg.wait_for_timeout(400)
            tg.screenshot(path=os.path.join(OUT, "04-team-step3-lego.png"))
        else:
            result["team"]["opened"] = "skipped (AK_TEAM_PASS 없음)"

        # ── 3. 새 탭은 다시 잠김 ──
        tg2 = b.new_page()
        tg2.goto("http://127.0.0.1:%d/?mode=team" % PORT, wait_until="load")
        tg2.wait_for_timeout(900)
        result["team"]["reopen_same_context"] = tg2.evaluate("""() => ({
          gateVisible: !!(document.querySelector('#teamGate') && !document.querySelector('#teamGate').hidden),
          locked: document.body.classList.contains('team-locked'),
          hasTeamName: (document.querySelector('#assignTop')||{}).textContent || ''
        })""")
        b.close()

    with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(json.dumps({k: (v if k != "public" else {kk: vv for kk, vv in v.items() if kk not in ("lego",)}) for k, v in result.items()}, ensure_ascii=False, indent=1)[:4000])


if __name__ == "__main__":
    main()
