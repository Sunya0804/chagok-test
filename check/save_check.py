#!/usr/bin/env python3
"""백업을 만들고, 되살리고, 폴더를 골라 자동 백업을 켜고, 앱을 지웠다 깔아 첫 화면에서 되살린다.
사용법: save_check.py <APK>"""
from hand import *

apk = sys.argv[1]


def any_tap(*labels):
    """안드로이드의 창은 판마다 대문자와 낱말이 조금씩 다르다."""
    for _ in range(8):
        w = next((x for x in words() if x.lower() in labels), None)
        if w: tap(w); return
        time.sleep(1)
    raise RuntimeError(f"{labels} 이 없다: {words()[:30]}")
def outside(): t = sh("dumpsys activity activities | grep -m1 topResumedActivity"); return PKG not in t
def seen(t, s=40):
    a = time.time()
    while time.time() - a < s:
        if has(t): return True
        time.sleep(1)
    return False
def scroll_to(t):
    for _ in range(8):
        if t in words(): return
        sh("input swipe 500 1700 500 900 300"); time.sleep(1)
def downloads():
    if not has("backup"): any_tap("show roots"); tap("Downloads", last=True); time.sleep(2)
def settings(): sh(f"am force-stop {PKG}"); launch(); tap("설정"); time.sleep(1)


try:
    ready(); sh("mkdir -p /sdcard/Download/backup; rm -f /sdcard/Download/*.zip /sdcard/Documents/*.zip"); begin(apk); sh("logcat -b crash -c")
    tap("지금 숫자 적기"); typed(0, "41500"); sh("input keyevent 111"); tap("저장"); time.sleep(1); launch(); expect("숫자를 적었다", has("41,500"))
    settings(); scroll_to("백업 파일 만들기"); tap("백업 파일 만들기"); time.sleep(4); expect("백업을 둘 곳을 묻는다", outside()); shot("70-save"); any_tap("save", "저장"); expect("백업을 만든다", seen("백업했어요")); shot("70-saved")

    settings(); scroll_to("백업에서 되살리기"); tap("백업에서 되살리기"); time.sleep(4); expect("되살릴 파일을 묻는다", outside()); shot("71-open")
    if not has("차곡-백업"): downloads()
    tap("차곡-백업", last=True, contains=True); expect("바꾸기 전에 내용을 보여 준다", seen("이 백업으로 바꿀까요?") and has("차 1대")); shot("71-ask"); tap("바꾸기"); expect("되살린다", seen("되살렸어요")); shot("71-done")

    settings(); scroll_to("자동 백업"); tap("자동 백업"); time.sleep(4); expect("자동 백업 폴더를 묻는다", outside()); shot("72-tree"); tap("Documents"); time.sleep(2); any_tap("use this folder", "이 폴더 사용"); time.sleep(1); shot("72-allow"); any_tap("allow", "허용")
    expect("자동 백업을 켜고 바로 한 번 한다", seen("첫 자동 백업을 마쳤어요")); shot("72-done"); n = sh("ls /sdcard/Documents"); expect(f"폴더에 백업이 있다 {n.strip()}", ".zip" in n)

    settings(); scroll_to("엑셀 파일로 내보내기"); tap("엑셀 파일로 내보내기"); time.sleep(4); any_tap("save", "저장"); expect("엑셀 파일로 내보낸다", seen("내보냈어요")); shot("73-csv")

    adb("uninstall", PKG); adb("install", apk); launch(); tap("백업 파일에서 되살리기"); time.sleep(4); expect("첫 화면에서 파일을 묻는다", outside())
    if not has("차곡-백업"): downloads()
    tap("차곡-백업", last=True, contains=True); expect("첫 화면에서도 내용을 보여 준다", seen("이 백업으로 바꿀까요?")); tap("바꾸기"); time.sleep(4)
    if has("나중에"): tap("나중에")   # 알림을 받을지 묻는 창
    expect("새로 깐 앱에 기록이 돌아온다", seen("41,500")); shot("74-first")
except Exception as e:
    shot("79-failed"); expect(f"끝까지 가기: {e}"[:600], False)
finally:
    finish()
