"""가상 폰에서 차곡이 스스로 업데이트하는 것을 겪어 본다. phone_check.py 와 data_check.py 가 부른다.
이 컴퓨터가 업데이트 서버 노릇을 한다(가상 폰에서는 10.0.2.2). 시험용으로 빌드한 앱만 이 주소를 본다."""
import hashlib, json, os, re, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


class Shop:
    """latest.json 과 설치 파일을 주는 서버. [cut] 이면 그만큼만 보내고 끊고, [slow] 면 천천히 준다."""
    def __init__(self):
        self.apk = b""; self.code = 0; self.sha = None; self.cut = 0; self.asked = []; me = self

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
                self.end_headers(); self.wfile.write(me.apk[at:at + me.cut] if me.cut else me.apk[at:]); self.close_connection = True
        self.s = ThreadingHTTPServer(("0.0.0.0", 8123), H); threading.Thread(target=self.s.serve_forever, daemon=True).start()

    def sell(self, path, code, sha=None): self.apk = open(path, "rb").read(); self.code = code; self.sha = sha; self.cut = 0; self.asked.clear()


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
    shop.sell(higher, 98); settings(); expect("설정에 업데이트가 있다", has("자동 업데이트")); shot("40-settings")
    # 처음 열 때 이미 찾아봤을 수 있어 버전을 눌러 다시 찾는다.
    tap("버전"); expect("새 버전을 찾는다", wait(lambda: has("98.0"))); shot("40-found")

    shop.sell(higher, 98, sha="0" * 64); tap("버전"); time.sleep(3); tap("98.0 받기", contains=True); expect("망가진 파일은 버리고 말한다", wait(lambda: has("원래 파일과 달라"))); shot("40-broken"); expect("망가진 파일은 깔리지 않는다", code() == had)
    shop.sell(fake, 98 + 1); tap("버전"); time.sleep(3); tap("99.0 받기", contains=True); expect("남의 열쇠로 서명한 차곡은 받지 않는다", wait(lambda: has("우리가 만든 차곡이 아니에요"))); shot("40-fake"); expect("남의 차곡은 깔리지 않는다", code() == had)

    shop.sell(higher, 98); shop.cut = 9_000_000; tap("버전"); time.sleep(3); tap("98.0 받기", contains=True); expect("받다 끊기면 말한다", wait(lambda: has("받던 것은 이어서"))); shot("40-cut"); shop.cut = 0
    # 언제 다시 받을지는 안드로이드가 정한다. 오래 걸리면 사람처럼 단추를 누른다.
    if not wait(lambda: has("98.0 설치하기"), 60): tap("98.0 받기", contains=True)
    expect("끊긴 데서부터 이어 받는다", wait(lambda: has("98.0 설치하기"), 90) and any("bytes=9000000-" in a for a in shop.asked)); print("      ", shop.asked, flush=True); shot("40-ready")

    sh(f"appops set {PKG} REQUEST_INSTALL_PACKAGES deny"); settings(); tap("98.0 설치하기"); expect("허용부터 받는다", has("허용하러 가기")); tap("허용하러 가기"); time.sleep(2); shot("41-allow"); w = p.words(); expect("안드로이드의 허용 화면이 열린다", any("Allow from this source" in x or "출처" in x for x in w))
    sh("input keyevent 4"); sh(f"appops set {PKG} REQUEST_INSTALL_PACKAGES allow"); settings(); expect("허용하면 맡긴다고 말한다", has("차곡을 쓰지 않을 때 설치해요")); tap("98.0 설치하기"); time.sleep(1); shot("41-ask"); tap("설치하기", last=True)
    asked = wait(lambda: has("Update") or has("업데이트"), 6) if not wait(lambda: code() == 98, 25) else False
    if asked: shot("41-system"); tap("Update")
    expect(f"눌러서 업데이트한다 (안드로이드가 {'물었다' if asked else '묻지 않았다'})", wait(lambda: code() == 98))
    told = lambda: any(f"pkg={PKG} " in n[:200] and "98.0으로 업데이트했어요" in n for n in sh("dumpsys notification --noredact").split("NotificationRecord("))
    expect("다 됐다고 알린다", wait(told, 40)); p.launch(); expect("업데이트한 뒤 바뀐 점을 권한다", has("업데이트했어요")); shot("41-after")

    # 앱을 막 닫았으면 받아만 두고 기다린다. 40분 뒤로 시계를 돌려, 미뤄 둔 일이 저절로 설치하는 것을 본다.
    def job(n): return sh(f"cmd jobscheduler run -f {PKG} {n}").strip()
    shop.sell(top, 99); time.sleep(35); sh("input keyevent 3"); time.sleep(3); print("      ", job(71), flush=True)
    got = lambda: any(f.startswith("99-") and f.endswith(".apk") for f in sh(f"ls /data/data/{PKG}/files/update").split())
    expect("막 닫은 앱은 건드리지 않고 받아만 둔다", wait(got, 90) and not wait(lambda: code() != 98, 12)); print("      ", sh(f"cmd jobscheduler get-job-state {PKG} 73").strip(), flush=True)
    sh("date @$(( $(date +%s) + 2400 ))"); time.sleep(2); print("      ", job(73), flush=True); done = wait(lambda: code() == 99, 60)
    expect("쓰지 않는 사이에 저절로 업데이트한다", done)
    if not done: print("      ", shop.asked, sh("date"), sh(f"cat /data/data/{PKG}/shared_prefs/*.xml | grep upd_"), sh("logcat -d | grep -E 'PackageInst|UpdateJob|AndroidRuntime' | tail -40"), flush=True)
    time.sleep(3); p.launch(); expect("저절로 바뀐 뒤에도 알려 준다", has("업데이트했어요")); shot("42-auto")
    expect("다음 날의 일이 다시 잡혀 있다", "UpdateJob" in sh(f"dumpsys jobscheduler {PKG}"))


def cell(p, top):
    """와이파이를 끄고 모바일 데이터만 남겨, 허락했을 때만 저절로 받는지 본다. [top] 은 더 새 판"""
    tap, has, shot, expect, sh, PKG = p.tap, p.has, p.shot, p.expect, p.sh, p.PKG; shop = open_shop(); shop.sell(top, 99)
    def job(): return sh(f"cmd jobscheduler run -s {PKG} 71 2>&1").strip()
    def got(s):
        t = time.time()
        while time.time() - t < s:
            if any(f.startswith("99-") and f.endswith(".apk") for f in sh(f"ls /data/data/{PKG}/files/update").split()): return True
            time.sleep(1.5)
        return False
    def settings():
        sh("input keyevent 3"); sh(f"am force-stop {PKG}"); p.launch(); tap("설정"); time.sleep(1)
        for _ in range(7): sh("input swipe 500 1900 500 500 250")
        time.sleep(1)
    sh(f"appops set {PKG} REQUEST_INSTALL_PACKAGES allow"); sh("svc data enable; svc wifi disable"); time.sleep(8); net = sh("dumpsys connectivity | grep -m1 'Active default network'").strip(); print("      ", net, sh("dumpsys connectivity | grep -oE 'Transports: [A-Z]+' | sort | uniq -c").split(), flush=True)
    # 앞 단계에서 와이파이로 받아 둔 것이 있으면 데이터로 받은 것처럼 보인다. 비우고 시작한다.
    sh(f"am force-stop {PKG}; rm -rf /data/data/{PKG}/files/update"); shop.asked.clear()
    settings(); expect("데이터로 받을지 고르는 줄이 있다", has("모바일 데이터로도 받기") and has("지금은 와이파이에서만 받아요")); shot("43-wifi")
    r = job(); expect(f"켜기 전에는 데이터로 받지 않는다 ({r})", not got(12) and "/a.apk" not in shop.asked)
    tap("모바일 데이터로도 받기"); expect("켜면 크기와 로밍을 말한다", has("해외 로밍 중에는 받지 않아요")); shot("43-cell")
    r = job(); expect(f"켜면 데이터로도 저절로 받는다 ({r})", got(90) and "/a.apk" in shop.asked); print("      ", shop.asked, sh(f"dumpsys jobscheduler {PKG} | grep -iE 'Required|Unsatisfied|/7[123]:' | head"), flush=True)
    sh("svc wifi enable"); time.sleep(8)
