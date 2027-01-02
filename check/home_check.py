#!/usr/bin/env python3
"""나간 그대로의 차곡이 공개 주소에서 새 판을 스스로 찾아 받고, 홈의 설치하기를 누르면 기록, 사진, 경로를 그대로 둔 채 바뀌는지 본다. 1.10 부터 쓴다.
사용법: home_check.py <나간 옛 APK> <몇 번>"""
import json
from hand import *
from seed import *

start, times = sys.argv[1], int(sys.argv[2]); now = json.load(open("latest.json")); want, name = now["code"], now["name"]


def code(): return int(re.search(r"versionCode=(\d+)", sh(f"dumpsys package {PKG}"))[1])
def wait(f, s):
    t = time.time()
    while time.time() - t < s:
        if f(): return True
        time.sleep(1.5)
    return False
def got(): return any(re.fullmatch(rf"{want}-[0-9a-f]+\.apk", f) for f in sh(f"ls /data/data/{PKG}/files/update").split())


ready()
for k in range(1, times + 1):
    try:
        begin(start); fill(); had = code(); before = all_of(); print("      ", had, {n: len(v) for n, v in before.items()}, flush=True)
        launch(); expect(f"{k}번째: 열어 두면 공개 주소에서 {name} 을 받는다", wait(got, 180)); expect(f"{k}번째: 홈에서 받아 뒀다고 말한다", wait(lambda: has(f"차곡 {name}") and has("받아 뒀어요"), 30)); shot(f"51-{k}-got"); expect(f"{k}번째: 누르기 전에는 그대로다", code() == had)
        tap("설치하기"); time.sleep(1)
        if has("허용하러 가기"):   # 처음 한 번은 이 출처의 앱 설치를 허용해야 한다
            shot(f"51-{k}-allow"); sh(f"appops set {PKG} REQUEST_INSTALL_PACKAGES allow"); sh("input keyevent 4"); time.sleep(1); launch(); tap("설치하기"); time.sleep(1)
        shot(f"51-{k}-ask"); tap("설치하기", last=True); time.sleep(5)
        w = next((x for x in words() if x.lower() in ("update", "install", "업데이트", "설치")), None) if code() == had else None
        if w: tap(w)
        expect(f"{k}번째: 눌러서 {name} 이 된다 (안드로이드가 {'물었다' if w else '묻지 않았다'})", wait(lambda: code() == want, 90)); time.sleep(3); launch(); expect(f"{k}번째: 바뀌었다고 말한다", has("업데이트했어요")); shot(f"52-{k}")
        stop(); after = all_of(); expect(f"{k}번째: 기록, 사진, 경로가 하나도 다르지 않다 {differ(before, after)}", not differ(before, after))
    except Exception as e:
        shot(f"59-{k}"); expect(f"{k}번째 끝까지 가기: {e}"[:600], False)
finish()
