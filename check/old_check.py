#!/usr/bin/env python3
"""옛 안드로이드에서 차곡이 뜨고, 새 판을 받아 서명을 가리고, 눌러서 업데이트되는지 본다.
사용법: old_check.py (prepare.py 가 만든 new.apk, 99.apk, fake.apk 가 있는 폴더에서)"""
from hand import *
import update_check


def code(): return int(re.search(r"versionCode=(\d+)", sh(f"dumpsys package {PKG}"))[1])
def wait(f, s=60):
    t = time.time()
    while time.time() - t < s:
        if f(): return True
        time.sleep(1.5)
    return False
def files(): return sh(f"ls /data/data/{PKG}/files/update").split()


try:
    ready(); print("      안드로이드", sh("getprop ro.build.version.release").strip(), flush=True); begin("new.apk"); sh("logcat -b crash -c"); had = code(); shot("80-home"); shop = update_check.open_shop()
    tap("지금 숫자 적기"); typed(0, "41500"); tap("저장")   # 옛 안드로이드에서는 ESC 가 창까지 닫는다
    time.sleep(2); expect("숫자가 적힌다", has("41,500"))
    for t in ("기록", "정비", "통계", "홈"): tap(t, last=True); shot("80-" + t)
    shop.sell("fake.apk", 99); sh(f"am force-stop {PKG}"); launch(); ok = wait(lambda: "upd_bad" in sh(f"cat /data/data/{PKG}/shared_prefs/chagok.xml"), 60); print("      ", sh(f"grep -h upd_ /data/data/{PKG}/shared_prefs/chagok.xml"), flush=True); expect("남의 열쇠로 서명한 차곡은 버린다", ok and not any(f.endswith(".apk") for f in files()) and "우리가 만든 차곡이 아니에요" in sh(f"cat /data/data/{PKG}/shared_prefs/chagok.xml"))
    shop.sell("99.apk", 99); sh(f"am force-stop {PKG}"); launch(); ok = wait(lambda: any(f.startswith("99-") and f.endswith(".apk") for f in files()), 90); print("      ", files(), sh(f"grep -h upd_ /data/data/{PKG}/shared_prefs/chagok.xml"), flush=True); expect("같은 열쇠로 서명한 새 판은 받아 둔다", ok)
    sh(f"appops set {PKG} REQUEST_INSTALL_PACKAGES allow"); time.sleep(3); shot("81-got"); tap("설치하기"); time.sleep(1); shot("81-ask"); tap("설치하기", last=True); time.sleep(8); shot("81-system")
    w = next((x for x in words() if x.lower() in ("install", "update", "설치", "업데이트")), None)
    if w and code() == had: tap(w)
    expect("눌러서 업데이트한다", wait(lambda: code() == 99, 90)); time.sleep(3); launch(); expect("기록이 그대로다", has("41,500")); shot("81-after")
except Exception as e:
    shot("89-failed"); expect(f"끝까지 가기: {e}"[:600], False)
finally:
    finish()
