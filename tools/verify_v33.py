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
    checks = []

    def ck(name, ok, detail=""):
        checks.append({"check": name, "ok": bool(ok), "detail": detail})
        return ok

    # ── v3.4 (P3) 정적 검사: 대외 소스(index.html)에 팀 이름이 한 건도 없어야 한다 ──
    #    검사어도 조각으로 만들었다 — 소스에 그 낱말을 그대로 두지 않으려고(치환 사고 방지)
    team_words = ["홍" + "보실", "기" + "획실", "디자" + "인실", "총" + "괄실"]
    tsrc = {w: src.count(w) for w in team_words if w in src}
    result["team_words_in_source"] = tsrc
    ck("P3-1 대외 소스 팀 이름 0건", not tsrc, str(tsrc))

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
            ratio.append(pg.evaluate("""() => ({r: document.documentElement.getAttribute('data-ratio'), ch: (document.querySelector('#pkgChannel')||{}).value, st: [stage.width, stage.height],
              chip: ((document.querySelector('#pkgChannelRatio')||{}).textContent||'').trim(),
              opt: (() => { const s = document.querySelector('#pkgChannel'); return s && s.options[s.selectedIndex] ? s.options[s.selectedIndex].textContent.trim() : ''; })(),
              note: ((document.querySelector('#pkgChannelNote')||{}).textContent||'').trim()})"""))
        result["public"]["ratio"] = ratio
        # P3-2: 비율 ↔ 채널 선택기 ‘표기’ 일치 (1:1 에서는 선택기 라벨이 다른 비율을 주장하지 않아야 한다)
        for x in ratio:
            opt, chip, note, v = x.get("opt", ""), x.get("chip", ""), x.get("note", ""), x.get("r")
            ok_chip = (v in chip)
            label_claims = [t for t in ("16:9", "9:16", "1:1") if t in opt]
            if v == "1:1":
                ok = ok_chip and not label_claims and ("1:1" in note)
            else:
                ok = ok_chip and (not label_claims)
            ck("P3-2 비율 %s ↔ 채널 표기" % v, ok, "칩=%s · 선택기=%s · 안내=%s" % (chip, opt, note[:60]))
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
        # P3-3: 실제 트리밍 슬라이더 input → ‘길이 N초’ 칩 즉시 갱신
        slide = pg.evaluate("() => window.AK_ALL.v33Slider(1, 'end', 4.0)")
        len_chip_ok = bool(slide) and ("%.1f" % slide["len"] in slide.get("chip", "")) and (slide.get("len") == slide.get("dur"))
        ck("P3-3 길이 칩 즉시 갱신", len_chip_ok, "슬라이더 뒤 칩=%s · len=%s · dur=%s" % ((slide or {}).get("chip"), (slide or {}).get("len"), (slide or {}).get("dur")))
        result["public"]["lego_slider"] = slide
        result["public"]["len_chips"] = pg.evaluate("() => window.AK_ALL.v33LenChips()")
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

        # ── 1-b. 모바일 390×844 — 장면 카메라 모션 칩 터치 높이(P3-4) ──
        mb = b.new_page(viewport={"width": 390, "height": 844})
        mb.goto("http://127.0.0.1:%d/" % PORT, wait_until="load")
        mb.wait_for_timeout(900)
        mb.evaluate("() => window.AK_ALL.goStep(3)")
        mb.wait_for_timeout(400)
        mseg = mb.evaluate("() => (window.AK_ALL.v32() || {}).motionSeg || null")
        result["mobile"] = {"motionSeg": mseg, "overflowX": mb.evaluate("() => Math.max(0, document.documentElement.scrollWidth - document.documentElement.clientWidth)")}
        mb.screenshot(path=os.path.join(OUT, "06-mobile-step3-motion.png"))
        mb.close()
        ck("P3-4 모바일 모션 칩 40px 이상", bool(mseg) and (mseg.get("min") or 0) >= 40 and (mseg.get("count") or 0) > 0, str(mseg))
        ck("모바일 가로 넘침 0", result["mobile"]["overflowX"] == 0, str(result["mobile"]["overflowX"]))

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

    # ── 회귀 체크(기존 항목) ──
    pub = result["public"]
    ck("대외 콘솔 에러 0", not pub.get("console_errors"), str(pub.get("console_errors")))
    ck("대외 금지어 0건", not (pub.get("forbidden_found") or []), str(pub.get("forbidden_found")))
    ck("대외 본문 내부어 0건", not (pub.get("returned_leaks") or []), str(pub.get("returned_leaks")))
    ck("5개국어", pub.get("langs") == ["ko", "en", "ja", "vi", "es"], str(pub.get("langs")))
    ck("가로 넘침 0", pub.get("overflowX") == 0, str(pub.get("overflowX")))
    ck("12px 이하 글자 0", pub.get("fonts_below12") == 0, str(pub.get("fonts_below12")))
    ck("캔버스 재생 변화", bool((pub.get("canvas_moves") or {}).get("changed")), str(pub.get("canvas_moves")))
    if forbid:
        left = result.get("source_leaks") or {}
        ck("소스 내부어 0건", not left, str(left))
    gate = (result.get("team") or {}).get("gate") or {}
    ck("내부 잠금 화면 표시", bool(gate.get("gateVisible")), str(gate))
    ck("틀린 열쇠말 거부", bool((result.get("team") or {}).get("wrong", {}).get("locked")), str((result.get("team") or {}).get("wrong")))
    gate_text = gate.get("text") or ""
    ck("잠금 화면 팀 이름 0건", not any(w in gate_text for w in team_words), gate_text[:80])
    if PASS:
        op = (result.get("team") or {}).get("opened") or {}
        ck("열쇠말 해제·팀 화면", (op.get("v33") or {}).get("vaultOpen") is True, "vaultOpen=%s" % ((op.get("v33") or {}).get("vaultOpen")))
        ck("해제 후 락 버튼", bool(op.get("lockBtn")), str(op.get("lockBtn")))
        ck("P3-5 해제 후 상황판 링크 주소 채움", bool(((op.get("v33") or {}).get("hubLink") or {}).get("hrefFilled")), str((op.get("v33") or {}).get("hubLink")))

    result["checks"] = checks
    result["pass"] = sum(1 for c in checks if c["ok"])
    result["fail"] = sum(1 for c in checks if not c["ok"])
    with open(os.path.join(OUT, "report.json"), "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    for c in checks:
        print(("✓" if c["ok"] else "✗") + " " + c["check"] + ("  — " + c["detail"] if c["detail"] else ""))
    print("\n통과 %d / %d · 실패 %d" % (result["pass"], len(checks), result["fail"]))
    return 1 if result["fail"] else 0


if __name__ == "__main__":
    sys.exit(main())
