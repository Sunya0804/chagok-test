#!/usr/bin/env python3
"""나간 그대로의 차곡이 공개 주소에서 지금 버전을 받아 저절로 바뀌는지 되풀이해 본다.
사용법: real_check.py <나간 옛 APK> <몇 번>"""
from hand import *
import json, update_check

start, times = sys.argv[1], int(sys.argv[2]); now = json.load(open("latest.json")); want, name = now["code"], now["name"]


def code(): return int(re.search(r"versionCode=(\d+)", sh(f"dumpsys package {PKG}"))[1])
def wait(f, s):
    t = time.time()
    while time.time() - t < s:
        if f(): return True
        time.sleep(1.5)
    return False
def files(): return sh(f"ls /data/data/{PKG}/files/update").split()
def closed(): return re.search(r"MainActivity.*?(?:mState|state)=STOPPED", sh("dumpsys activity activities").replace("\n", " ")) is not None


ready()
for k in range(1, times + 1):
    try:
        begin(start); had = code(); sh(f"appops set {PKG} REQUEST_INSTALL_PACKAGES allow"); sh("input keyevent 3"); print("      닫힘", wait(closed, 20), flush=True); time.sleep(12)
        sh(f"cmd jobscheduler run -f {PKG} 71"); got = wait(lambda: any(re.fullmatch(rf"{want}-[0-9a-f]+\.apk", f) for f in files()), 180)
        expect(f"{k}번째: 공개 주소에서 {name} 을 받는다", got); expect(f"{k}번째: 막 닫은 앱은 건드리지 않는다", code() == had)
        # 앱을 닫고 30분이 지나야 설치한다. 시계를 40분 뒤로 돌린다.
        sh("date @$(( $(date +%s) + 2400 ))"); time.sleep(2); print("      ", sh(f"cmd jobscheduler run -f {PKG} 73").strip(), flush=True); done = wait(lambda: code() == want, 60); expect(f"{k}번째: 저절로 {name} 이 된다", done)
        if not done: print(sh("date"), files(), sh(f"grep -h upd_ /data/data/{PKG}/shared_prefs/*.xml"), sh(f"dumpsys jobscheduler {PKG} | grep -E '/7[123]:'"), sh("logcat -d -v time | grep -E 'PackageInstallerSession|SilentUpdate|UpdateJob' | cut -c1-240 | tail -30"), flush=True)
        time.sleep(3); j = update_check.jobs(sys.modules["__main__"]); expect(f"{k}번째: 바뀐 뒤 맡겨 둔 업데이트 일이 없다 {j}", not any("update" in x.lower() for x in j)); launch(); expect(f"{k}번째: 기록이 남고 바뀌었다고 말한다", has("EV6") and has("업데이트했어요")); shot(f"50-{k}")
    except Exception as e:
        shot(f"59-{k}"); expect(f"{k}번째 끝까지 가기: {e}", False)
finish()
