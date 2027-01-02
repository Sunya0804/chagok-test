"""가상 폰을 누르고 읽는 손발. 다른 시험이 함께 쓴다."""
import os, re, subprocess, sys, time
import xml.etree.ElementTree as ET

PKG = "app.chagok"
HERE = os.path.dirname(os.path.abspath(__file__))
out = os.environ.get("SHOTS", "shots"); os.makedirs(out, exist_ok=True)
bad = []


def adb(*a, check=True, binary=False):
    r = subprocess.run(["adb", *a], capture_output=True, timeout=90)
    if check and r.returncode:
        raise RuntimeError(f"adb {a}: {r.stderr.decode()[:300]}")
    return r.stdout if binary else r.stdout.decode(errors="replace")


def sh(cmd, check=False):
    return adb("shell", cmd, check=check)


def nodes():
    for _ in range(6):
        sh("rm -f /sdcard/ui.xml; uiautomator dump /sdcard/ui.xml")
        t = sh("cat /sdcard/ui.xml")
        if "<hierarchy" in t:
            got = list(ET.fromstring(t[t.index("<"):]).iter("node"))
            hung = [n.get("text") for n in got if "isn't responding" in (n.get("text") or "")]
            wait = [n for n in got if n.get("text") == "Wait"]
            if hung and wait and "차곡" not in hung[0]:   # 가상 폰의 다른 앱이 늦는 것이다. 우리 앱이면 그대로 두어 실패하게 한다.
                x1, y1, x2, y2 = map(int, re.findall(r"\d+", wait[0].get("bounds"))); sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}"); time.sleep(3)
                continue
            return got
        time.sleep(1)
    raise RuntimeError("화면을 읽지 못했다")


def words():
    return [n.get(k) for n in nodes() for k in ("text", "content-desc") if n.get(k)]


def tap(label, last=False, contains=False):
    for k in range(10):
        hit = [n for n in nodes() if any((label in (n.get(k) or "")) if contains else n.get(k) == label for k in ("text", "content-desc"))]
        if hit:
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", (hit[-1] if last else hit[0]).get("bounds")))
            sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
            time.sleep(1.2)
            return
        time.sleep(1)
        if k >= 3:   # 화면 아래에 있을 수 있다
            sh("input swipe 500 1500 500 900 300"); time.sleep(1)
    raise RuntimeError(f"'{label}' 이 화면에 없다: {words()}")


def typed(index, text):
    edits = [n for n in nodes() if n.get("class") == "android.widget.EditText"]
    x1, y1, x2, y2 = map(int, re.findall(r"\d+", edits[index].get("bounds")))
    sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}")
    time.sleep(0.6)
    sh(f"input text {text}")
    time.sleep(0.6)


def shot(name):
    open(f"{out}/{name}.png", "wb").write(adb("exec-out", "screencap", "-p", binary=True))


def print_shots():
    """작게 줄인 화면을 기록에도 남긴다. 파일을 내려받지 않고도 볼 수 있게."""
    try:
        import base64, io
        from PIL import Image
    except ImportError:
        return
    for f in sorted(os.listdir(out)):
        im = Image.open(f"{out}/{f}").convert("RGB"); im.thumbnail((400, 900)); b = io.BytesIO(); im.save(b, "JPEG", quality=70)
        print(f"@@{f}@@{base64.b64encode(b.getvalue()).decode()}", flush=True)


def expect(what, ok):
    print(("통과  " if ok else "실패  ") + what, flush=True)
    if not ok:
        bad.append(what)


def has(t):
    return any(t in w for w in words())


def launch():
    sh(f"am start -W -n {PKG}/.ui.MainActivity")
    time.sleep(2)


def ready():
    """시계를 돌리고 받은 파일을 볼 수 있게 하고, 다른 앱이 멈췄다는 창을 숨긴다."""
    adb("wait-for-device"); adb("root", check=False); time.sleep(3); adb("wait-for-device")
    sh("settings put global hide_error_dialogs 1; settings put global auto_time 0; settings put global auto_time_zone 0; cmd alarm set-timezone Asia/Seoul; cmd locale set-app-locales " + PKG + " --locales ko-KR")
    sh("settings put secure accessibility_interactive_ui_timeout_ms 20000; settings put secure accessibility_non_interactive_ui_timeout_ms 20000")


def hide():
    """키보드가 떠 있을 때만 내린다. 안드로이드 12 까지는 키보드가 없을 때 ESC 가 뒤로 가기가 된다."""
    time.sleep(1)
    if "mInputShown=true" in sh("dumpsys input_method"): sh("input keyevent 111"); time.sleep(0.6)


def begin(apk):
    """새로 깔고 전기차 한 대로 시작한다."""
    adb("uninstall", PKG, check=False); adb("install", apk); launch(); tap("기아"); tap("EV6"); hide(); tap("다음"); typed(0, "41000"); hide(); tap("다음"); tap("시작하기"); time.sleep(1); sh(f"pm grant {PKG} android.permission.POST_NOTIFICATIONS")
    if has("나중에"): tap("나중에")


def no_crash():
    crash = [l for l in adb("logcat", "-d", "-b", "crash", check=False).splitlines() if l.strip()]; ours = PKG in "\n".join(crash)
    if ours: print("\n".join(crash[-60:]), flush=True)
    return not ours


def finish():
    stuck = [l for l in adb("logcat", "-d", "-b", "all", check=False).splitlines() if f"ANR in {PKG}" in l]
    expect("멈추거나 죽지 않는다", no_crash() and not stuck); print_shots(); sys.exit(1 if bad else 0)
