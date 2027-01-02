#!/usr/bin/env python3
"""내보낼 그대로의 차곡을 나간 1.9 위에 덮어, 1.9 가 맡겨 둔 업데이트 일이 없어지고 닫혀 있는 동안 찾지 않는지 본다.
사용법: closed_check.py <나간 1.9 APK> <새 APK>"""
from hand import *
import update_check

me = sys.modules["__main__"]; was, now = sys.argv[1:3]
def at(): m = re.search(r'upd_at" value="(\d+)"', sh(f"cat /data/data/{PKG}/shared_prefs/*.xml")); return int(m[1]) if m else 0
def files(): return sh(f"ls -l /data/data/{PKG}/files/update 2>/dev/null").strip()
def code(): return int(re.search(r"versionCode=(\d+)", sh(f"dumpsys package {PKG}"))[1])
class Quiet: asked = []


try:
    ready(); begin(was); sh(f"appops set {PKG} REQUEST_INSTALL_PACKAGES allow"); sh("input keyevent 3"); time.sleep(3); j = update_check.jobs(me); print("      ", j, flush=True); expect("1.9 는 업데이트 일을 맡겨 두었다", any("UpdateJob" in x for x in j)); had = code()
    adb("install", "-r", now); time.sleep(12); j = update_check.jobs(me); print("      ", j, flush=True); expect(f"덮으면 열기 전에도 맡겨 둔 일이 없어진다 ({had} → {code()})", not any("update" in x.lower() for x in j) and code() > had)
    launch(); expect("기록이 그대로다", has("EV6")); time.sleep(6); t = at(); expect("열면 새 버전을 찾아본다", t > 0); print("      ", sh(f"grep -h upd_ /data/data/{PKG}/shared_prefs/*.xml"), flush=True); shot("70-home")
    f = files(); update_check.closed(me, Quiet); expect("닫혀 있는 사흘 동안 찾아본 때가 그대로다", at() == t); expect("받아 둔 것도 그대로다", files() == f)
    sh("reboot"); time.sleep(20); adb("wait-for-device")
    for _ in range(60):
        if sh("getprop sys.boot_completed").strip() == "1": break
        time.sleep(3)
    time.sleep(60); adb("root", check=False); time.sleep(3); adb("wait-for-device"); j = update_check.jobs(me); print("      ", j, flush=True); expect("폰을 껐다 켜도 업데이트 일이 생기지 않는다", not any("update" in x.lower() for x in j)); expect("껐다 켜도 찾지 않는다", at() == t)
    sh("input keyevent 82"); launch(); time.sleep(6); expect("다시 열면 다시 찾아본다", at() != t)
except Exception as e:
    shot("79-failed"); expect(f"끝까지 가기: {e}", False)
finally:
    finish()
