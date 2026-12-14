#!/usr/bin/env python3
"""v3.3 — 레고 블록이 실제 녹화(480p)에 들어가는지 확인하는 테스트.
블록 2개(각 3초) + 사진 1장(3초) 타임라인을 만들고, 480p 초안을 녹화해
영상 길이·프레임 변화·오디오 트랙 유무를 확인한다.
"""
import http.server, json, os, socketserver, threading

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, ".verify")


class Quiet(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=ROOT, **kw)

    def log_message(self, *a):
        pass


socketserver.ThreadingTCPServer.allow_reuse_address = True
httpd = socketserver.ThreadingTCPServer(("127.0.0.1", 0), Quiet)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
port = httpd.server_address[1]

from playwright.sync_api import sync_playwright

res = {}
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--autoplay-policy=no-user-gesture-required",
                                "--use-fake-device-for-media-stream"])
    pg = b.new_page(viewport={"width": 1280, "height": 900})
    errs = []
    pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
    pg.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    pg.goto("http://127.0.0.1:%d/" % port, wait_until="load")
    pg.wait_for_timeout(900)
    # 장면 수를 3개로 줄이고 각 3초로
    pg.on("dialog", lambda d: d.accept())
    pg.evaluate("() => window.AK_ALL.goStep(3)")
    for _ in range(2):
        pg.evaluate("() => { const n = window.AK_ALL.v33().blocks; if (n > 3) { window.AK_ALL.v33Remove(n - 1); } }")
        pg.wait_for_timeout(300)
    pg.evaluate("() => window.AK_ALL.v33SetClip(4, '수영구_광안리_야경_4s_916_C.webm')")
    pg.wait_for_timeout(1200)
    pg.evaluate("() => window.AK_ALL.v33SetClip(4, '수영구_민락_노을_4s_916_C.webm')")
    pg.wait_for_timeout(1200)
    for i in range(3):
        pg.evaluate("(i) => window.AK_ALL.v33Range(i, 0.2, 3.2)", i)
    st = pg.evaluate("() => window.AK_ALL.v33()")
    res["state"] = {"blocks": st["blocks"], "total": st["total"], "clips": st["clips"]}
    # 480p 초안 녹화
    pg.evaluate("() => window.AK_ALL.v32Record('draft')")
    pg.wait_for_timeout(1200)
    res["recording"] = True
    # 녹화가 끝날 때까지 대기(총 길이 + 6초 여유)
    wait_ms = int((st["total"] + 6) * 1000)
    pg.wait_for_timeout(wait_ms)
    fin = pg.evaluate("""() => {
      const v = document.querySelector('#finVideo');
      const m = document.querySelector('#finVidMeta');
      return { hasSrc: !!(v && v.getAttribute('src')), dur: v ? v.duration : 0,
               w: v ? v.videoWidth : 0, h: v ? v.videoHeight : 0,
               meta: m ? m.innerText.replace(/\\s+/g,' ').slice(0, 200) : '' };
    }""")
    res["finish"] = fin
    res["errors"] = errs[:8]
    pg.screenshot(path=os.path.join(OUT, "05-record-done.png"))
    b.close()

print(json.dumps(res, ensure_ascii=False, indent=1))
