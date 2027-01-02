#!/usr/bin/env python3
"""나간 옛 판에 기록, 사진, 경로를 채우고 그 위에 새 판을 덮어 하나도 달라지지 않는지, 옛 판이 만든 백업이 새 판에서 그대로 되살아나는지 본다.
사용법: upgrade_check.py <새 APK> <옛 APK>…"""
from hand import *
from seed import *

new = sys.argv[1]
def any_tap(*labels):
    for _ in range(8):
        w = next((x for x in words() if x.lower() in labels), None)
        if w: tap(w); return
        time.sleep(1)
    raise RuntimeError(f"{labels} 이 없다: {words()[:30]}")
def seen(t, s=40):
    a = time.time()
    while time.time() - a < s:
        if has(t): return True
        time.sleep(1)
    return False
def settings(to):
    stop(); launch(); tap("설정"); time.sleep(1)
    for _ in range(9):
        if to in words(): break
        sh("input swipe 500 1700 500 900 300"); time.sleep(1)
    tap(to)
def docs(): return sh("ls /sdcard/Documents").split("\n")


def begin_first(apk):
    """1.0 은 차 이름을 적는 것부터 묻는다."""
    adb("uninstall", PKG, check=False); adb("install", apk); launch(); typed(0, "EV6"); sh("input keyevent 111"); tap("다음"); typed(0, "41000"); sh("input keyevent 111"); tap("다음"); tap("다음"); typed(0, "40000"); sh("input keyevent 111"); tap("시작하기"); time.sleep(1); sh(f"pm grant {PKG} android.permission.POST_NOTIFICATIONS")
    if has("나중에"): tap("나중에")


def one(apk, auto):
    sh("rm -rf /sdcard/Download/*.zip /sdcard/Documents/*.zip"); (begin_first if apk == "old.apk" else begin)(apk); fill(); launch(); tap("기록", last=True); time.sleep(1); expect(f"{apk}: 채운 기록이 보인다", has("통행료")); shot(f"40-{apk[:-4]}"); stop(); had = all_of(); print("      ", {k: len(v) for k, v in had.items()}, journal(), flush=True)
    settings("백업 파일 만들기"); time.sleep(4); any_tap("save", "저장"); expect(f"{apk}: 옛 판이 백업을 만든다", seen("백업했어요"))
    if auto:
        sh("echo x > /sdcard/Documents/내사진.zip"); settings("자동 백업"); time.sleep(4); tap("Documents"); time.sleep(2); any_tap("use this folder", "이 폴더 사용"); time.sleep(1); any_tap("allow", "허용"); expect(f"{apk}: 옛 판이 자동 백업을 한다", seen("첫 자동 백업을 마쳤어요")); print("      ", docs(), flush=True)
    stop(); before = all_of(); expect(f"{apk}: 백업하는 동안 기록이 그대로다 {differ(had, before)}", not differ(had, before))
    adb("install", "-r", new); launch(); time.sleep(5); expect(f"{apk} 위에 덮으면 바로 뜬다", has("EV6")); shot(f"41-{apk[:-4]}"); stop(); after = all_of(); expect(f"{apk} 위에 덮어도 기록, 사진, 경로가 하나도 다르지 않다 {differ(before, after)}", not differ(before, after)); m = journal(); print("      ", m, flush=True); expect(f"기록이 한 파일에 모여 있다 {m}", m[0] == "한 파일" and not any("wal" in x for x in m[1]))
    if auto:
        # 덮은 뒤에 기록을 고치면 쓰던 폴더에 이어서 백업한다
        sh("touch -d '2026-12-20 09:00' /sdcard/Documents/내사진.zip"); launch(); tap("지금 숫자 적기"); typed(0, "42000"); sh("input keyevent 111"); tap("저장"); time.sleep(2); sh("input keyevent 3"); time.sleep(6); d = [x for x in docs() if x.strip()]; print("      ", d, flush=True)
        expect(f"{apk}: 쓰던 폴더에 이어서 백업한다 {d}", sorted(d)[:1] != [] and len([x for x in d if re.fullmatch(r"차곡-자동-\d{4}-\d\d-\d\d\.zip", x)]) == 1 and "내사진.zip" in d and len(d) == 2)
        import zipfile, io, json as js
        z = zipfile.ZipFile(io.BytesIO(adb("exec-out", "cat /sdcard/Documents/차곡-자동-*.zip", binary=True))); j = js.loads(z.read("data.json")); expect("그 백업에 방금 적은 숫자와 사진, 경로가 있다", any(x.get("odo") == 42000 for x in j["rec"]) and sum(n.startswith("photos/") for n in z.namelist()) == 5 and sum(n.startswith("tracks/") for n in z.namelist()) == 12)
    wipe(); expect("비웠다", not rows()["rec"]); settings("백업에서 되살리기"); time.sleep(4)
    if not has("차곡-백업"):
        if not has("backup"): any_tap("show roots"); tap("Downloads", last=True); time.sleep(2)
    tap("차곡-백업", last=True, contains=True); ok = seen("이 백업으로 바꿀까요?"); shot(f"42-{apk[:-4]}"); expect(f"{apk} 이 만든 백업의 내용을 보여 준다", ok and has("차 1대")); tap("바꾸기"); expect(f"{apk} 이 만든 백업을 되살린다", seen("되살렸어요")); time.sleep(2); stop(); got = all_of(); expect(f"되살리면 옛 판의 기록, 사진, 경로와 하나도 다르지 않다 {differ(before, got)}", not differ(before, got))
    return before


try:
    ready(); sh("logcat -b crash -c")
    for k, apk in enumerate(sys.argv[2:]): before = one(apk, k == 0 and apk.startswith("real"))
    # 앱을 지웠다 깔고, 전에 쓰던 자동 백업 폴더를 다시 고른다.
    sh("rm -f /sdcard/Documents/*"); adb("push", "/dev/null", "/sdcard/Documents/빈.txt"); sh("cp /sdcard/Download/차곡-백업*.zip /sdcard/Documents/차곡-자동-2026-12-30.zip; cp /sdcard/Download/차곡-백업*.zip /sdcard/Documents/차곡-자동-$(date +%F).zip"); was = sh("md5sum /sdcard/Documents/차곡-자동-$(date +%F).zip").split()[0]
    begin(new); settings("자동 백업"); time.sleep(4); tap("Documents"); time.sleep(2); any_tap("use this folder", "이 폴더 사용"); time.sleep(1); any_tap("allow", "허용"); ok = seen("이 폴더에 전에 만든 백업이 있어요"); shot("43-found"); expect("다시 깔고 같은 폴더를 고르면 되살릴지 먼저 묻는다", ok)
    tap("그대로 시작"); expect("그대로 시작한다", seen("첫 자동 백업을 마쳤어요")); d = docs(); print("      ", d, flush=True); left = sh("md5sum /sdcard/Documents/*앞의*").split(); expect(f"오늘 만든 전의 백업도 이름만 바뀌어 남는다 {d}", left[:1] == [was] and "차곡-자동-2026-12-30.zip" in d)
    begin(new); settings("자동 백업"); time.sleep(4); tap("Documents"); time.sleep(2); any_tap("use this folder", "이 폴더 사용"); time.sleep(1); any_tap("allow", "허용"); expect("또 깔아도 묻는다", seen("이 폴더에 전에 만든 백업이 있어요")); tap("되살리기"); expect("거기서 바로 되살릴 수 있다", seen("이 백업으로 바꿀까요?")); shot("43-restore"); tap("바꾸기"); expect("되살렸다고 말한다", seen("되살렸어요")); shot("43-restored")
except Exception as e:
    shot("49-failed"); expect(f"끝까지 가기: {e}"[:600], False)
finally:
    finish()
