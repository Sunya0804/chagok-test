"""가상 폰에서 차곡이 스스로 업데이트하는 것을 겪어 본다. phone_check.py 와 data_check.py 가 부른다.
이 컴퓨터가 업데이트 서버 노릇을 한다(가상 폰에서는 10.0.2.2). 시험용으로 빌드한 앱만 이 주소를 본다."""
import hashlib, json, os, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Shop:
    """latest.json 과 설치 파일을 주는 서버. [cut] 이면 그만큼만 보내고 끊고, [slow] 면 1초에 그만큼씩 천천히 준다."""
    def __init__(self):
        self.apk = b""; self.code = 0; self.sha = None; self.cut = 0; self.slow = 0; self.asked = []; me = self

        class H(BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"
            def log_message(self, *a): pass
            def do_GET(self):
                r = self.headers.get("Range"); me.asked.append(self.path + (f" {r}" if r else ""))
                if self.path == "/latest.json":
                    b = json.dumps({"code": me.code, "name": f"{me.code}.0", "url": "a.apk", "size": len(me.apk), "sha256": me.sha or hashlib.sha256(me.apk).hexdigest(), "notes": ["시험으로 만든 새 버전이에요"]}).encode()
                    self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b); return
                tag = '"%s"' % hashlib.md5(me.apk).hexdigest(); at = int(re.findall(r"\d+", r)[0]) if r and self.headers.get("If-Range") == tag else 0
                self.send_response(206 if at else 200); self.send_header("ETag", tag); self.send_header("Content-Length", str(len(me.apk) - at))
                if at: self.send_header("Content-Range", f"bytes {at}-{len(me.apk) - 1}/{len(me.apk)}")
                self.end_headers(); b = me.apk[at:at + me.cut] if me.cut else me.apk[at:]; self.close_connection = True
                try:
                    while b:
                        n = me.slow // 4 or len(b); self.wfile.write(b[:n]); b = b[n:]
                        if me.slow: time.sleep(0.25)
                except OSError: pass
        self.s = ThreadingHTTPServer(("0.0.0.0", 8123), H); threading.Thread(target=self.s.serve_forever, daemon=True).start()

    def sell(self, path, code, sha=None): self.apk = open(path, "rb").read(); self.code = code; self.sha = sha; self.cut = self.slow = 0; self.asked.clear()


_shop = None
def open_shop():
    global _shop; _shop = _shop or Shop(); return _shop


def run(p, mine, higher, top, fake):
    """[p] 는 phone_check 의 손발(tap, has, shot, expect, sh, launch), [mine] 은 지금 버전, 뒤는 98, 99 판과 남의 열쇠로 서명한 99 판"""
    tap, has, shot, expect, sh, PKG = p.tap, p.has, p.shot, p.expect, p.sh, p.PKG; shop = open_shop()
    def code(): return int(re.search(r"versionCode=(\d+)", sh(f"dumpsys package {PKG}"))[1])
    def wait(f, s=60):
        t = time.time()
        while time.time() - t < s:
            if f(): return True
            time.sleep(1.5)
        return False
    def settings():
        sh("input keyevent 3"); sh(f"am force-stop {PKG}"); p.launch(); tap("설정"); time.sleep(1)
        for _ in range(7): sh("input swipe 500 1900 500 500 250")
        time.sleep(1)
    sh("settings put secure accessibility_interactive_ui_timeout_ms 20000; settings put secure accessibility_non_interactive_ui_timeout_ms 20000")   # 시험이 읽을 동안 띠를 오래 둔다
    sh(f"pm grant {PKG} android.permission.POST_NOTIFICATIONS")
    had = code(); expect("새로 깐 판이 뜬다", had == mine)
    def part(c): return int(sh(f"stat -c %s /data/data/{PKG}/files/update/{c}-*.part 2>/dev/null").strip() or 0)
    def got(c): return any(f.startswith(f"{c}-") and f.endswith(".apk") for f in sh(f"ls /data/data/{PKG}/files/update").split())
    shop.sell(higher, had); settings(); expect("설정에 업데이트가 있다", has("자동 업데이트") and has("차곡을 열 때만")); shot("40-settings"); tap("버전"); expect("새 버전이 없으면 없다고 한다", wait(lambda: has("새 버전이 없어요"), 20))

    shop.sell(higher, 98, sha="0" * 64); settings(); expect("열면 스스로 찾고, 망가진 파일은 버리고 말한다", wait(lambda: has("원래 파일과 달라"))); shot("40-broken"); expect("망가진 파일은 깔리지 않는다", code() == had)
    shop.sell(fake, 99); settings(); expect("남의 열쇠로 서명한 차곡은 받지 않는다", wait(lambda: has("우리가 만든 차곡이 아니에요"))); shot("40-fake"); expect("남의 차곡은 깔리지 않는다", code() == had)

    # 받는 동안 닫으면 멈추고, 열면 그 자리부터 잇는다.
    shop.sell(higher, 98); shop.slow = 1_000_000; sh(f"am force-stop {PKG}"); p.launch(); expect("열면 받기 시작한다", wait(lambda: part(98) > 1_000_000, 40)); sh("input keyevent 3"); time.sleep(4); a = part(98); n = len(shop.asked); time.sleep(40); b = part(98)
    expect(f"닫으면 받기를 멈추고 더 묻지 않는다 ({a} → {b})", 0 < a == b < len(shop.apk) and len(shop.asked) == n); shop.slow = 0; shop.cut = 9_000_000; p.launch(); wait(lambda: part(98) >= a + 9_000_000, 30); shop.cut = 0
    expect("다시 열면 이어 받고, 끊겨도 떠 있는 동안 또 이어 받는다", wait(lambda: got(98), 90)); print("      ", shop.asked, flush=True); expect("받은 자리부터 이었다", sum("bytes=" in x for x in shop.asked) >= 2)
    expect("홈에서 받아 뒀다고 말한다", wait(lambda: has("차곡 98.0을 받아 뒀어요"), 15)); shot("40-home"); time.sleep(5); expect("누르기 전에는 설치하지 않는다", code() == had)

    sh(f"appops set {PKG} REQUEST_INSTALL_PACKAGES deny"); tap("설치하기"); expect("허용부터 받는다", has("허용하러 가기")); shot("41-need"); tap("허용하러 가기"); time.sleep(2); shot("41-allow"); w = p.words(); expect("안드로이드의 허용 화면이 열린다", any("Allow from this source" in x or "출처" in x for x in w))
    sh("input keyevent 4"); sh(f"appops set {PKG} REQUEST_INSTALL_PACKAGES allow"); p.launch(); tap("설치하기"); time.sleep(1); shot("41-ask"); tap("설치하기", last=True)
    asked = wait(lambda: has("Update") or has("업데이트"), 6) if not wait(lambda: code() == 98, 25) else False
    if asked: shot("41-system"); tap("Update")
    expect(f"눌러서 업데이트한다 (안드로이드가 {'물었다' if asked else '묻지 않았다'})", wait(lambda: code() == 98))
    told = lambda: any(f"pkg={PKG} " in n[:200] and "98.0으로 업데이트했어요" in n for n in sh("dumpsys notification --noredact").split("NotificationRecord("))
    expect("다 됐다고 알린다", wait(told, 40)); p.launch(); expect("업데이트한 뒤 바뀐 점을 권한다", has("업데이트했어요")); shot("41-after")

    # 적는 동안 새 판이 와도 적던 것은 그대로다.
    shop.sell(top, 99); shop.slow = 4_000_000; time.sleep(65); sh("input keyevent 3"); time.sleep(1); p.launch(); tap("새로 적기"); tap("충전" if has("충전") else "주유"); p.typed(0, "43210"); ok = wait(lambda: got(99), 60); time.sleep(3)
    expect("적는 동안에는 받아만 두고 화면과 적던 숫자를 그대로 둔다", ok and code() == 98 and any("43,210" in x or "43210" in x for x in p.words())); shot("42-writing"); sh("input keyevent 111"); sh("input keyevent 4"); time.sleep(1)
    for w in ("버리기", "나가기"):
        if has(w): tap(w); break
    closed(p, shop); expect("받아 둔 것이 있어도 닫혀 있을 때 설치하지 않는다", code() == 98)
    p.launch(); tap("설치하기"); time.sleep(1); tap("설치하기", last=True); expect("다음 판도 눌러서 업데이트한다", wait(lambda: code() == 99, 60)); time.sleep(3); p.launch(); expect("바뀐 뒤에도 알려 준다", has("업데이트했어요")); shot("42-again")


def jobs(p): return [l.strip() for l in p.sh(f"dumpsys jobscheduler {p.PKG}").splitlines() if "JOB #" in l and p.PKG in l]


def closed(p, shop):
    """닫아 둔 채 사흘을 보낸다. 그동안 서버에 오는 물음도, 맡겨 둔 업데이트 일도 없어야 한다."""
    sh, expect = p.sh, p.expect; sh("input keyevent 3"); time.sleep(5); n = len(shop.asked); left = jobs(p)
    for k in range(3):
        sh("date @$(( $(date +%s) + 86400 ))"); time.sleep(3); sh("dumpsys battery unplug; cmd deviceidle force-idle; cmd deviceidle unforce; dumpsys battery reset")
        for i in (71, 72, 73): left += [x for x in [sh(f"cmd jobscheduler run -f {p.PKG} {i} 2>&1").strip()] if "Running job" in x]
        time.sleep(15)
    expect(f"닫혀 있는 사흘 동안 아무것도 묻지 않는다 {shop.asked[n:]}", len(shop.asked) == n); expect(f"안드로이드에 맡겨 둔 업데이트 일이 없다 {left}", not [x for x in left if "update" in x.lower() or "Running" in x])


def cell(p, top):
    """와이파이를 끄고 모바일 데이터만 남겨, 허락했을 때만 누르지 않아도 받는지 본다. [top] 은 더 새 판"""
    tap, has, shot, expect, sh, PKG = p.tap, p.has, p.shot, p.expect, p.sh, p.PKG; shop = open_shop(); shop.sell(top, 99)
    def got(s):
        t = time.time()
        while time.time() - t < s:
            if any(f.startswith("99-") and f.endswith(".apk") for f in sh(f"ls /data/data/{PKG}/files/update").split()): return True
            time.sleep(1.5)
        return False
    def fresh(): sh(f"am force-stop {PKG}; rm -rf /data/data/{PKG}/files/update"); shop.asked.clear(); p.launch(); time.sleep(3)
    def settings():
        tap("설정"); time.sleep(1)
        for _ in range(7): sh("input swipe 500 1900 500 500 250")
        time.sleep(1)
    sh(f"appops set {PKG} REQUEST_INSTALL_PACKAGES allow"); sh("svc data enable; svc wifi disable"); time.sleep(8)
    for k in range(30):   # 가상 폰의 모바일 데이터가 늦게 붙을 때가 있다
        if not re.search(r"Active default network: (?!none)\d", sh("dumpsys connectivity")): time.sleep(3); sh("svc data disable; svc data enable") if k == 12 else None
        else: break
    net = sh("dumpsys connectivity | grep -m1 'Active default network'").strip(); print("      ", net, sh("dumpsys connectivity | grep -oE 'Transports: [A-Z]+' | sort | uniq -c").split(), flush=True)
    fresh(); expect("데이터에서는 나왔다고만 말한다", has("차곡 99.0이 나왔어요") and has("와이파이에서 차곡을 열면 받아 둬요")); shot("43-home"); expect("켜기 전에는 데이터로 받지 않는다", not got(12) and shop.asked == ["/latest.json"])
    tap("지금 받기", contains=True); expect("누르면 데이터로도 받고 설정에서 보여 준다", got(60) and "/a.apk" in shop.asked and has("99.0을 받아 뒀어요")); shot("43-hand")
    fresh(); settings(); expect("데이터로 받을지 고르는 줄이 있다", has("모바일 데이터로도 받기") and has("지금은 와이파이에서만 받아요")); shot("43-wifi"); expect("아직 받지 않았다", "/a.apk" not in shop.asked)
    tap("모바일 데이터로도 받기"); expect("켜면 크기와 로밍을 말한다", has("해외 로밍 중에는 받지 않아요")); expect("켜면 데이터로도 받는다", got(60)); shot("43-cell")
    fresh(); expect("켜 둔 뒤에는 열기만 해도 받는다", got(60)); print("      ", shop.asked, flush=True)
    sh("svc wifi enable"); time.sleep(8)
