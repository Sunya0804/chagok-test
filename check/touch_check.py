#!/usr/bin/env python3
"""1.11 에서 고친 것을 진짜 안드로이드에서 눌러 본다. 최근에 간 곳, 돌려도 남는 창, 갤러리에 남지 않는 영수증 사진, 전에 적은 주행거리 고치기, 아주 큰 글자.
사용법: touch_check.py <APK>"""
from hand import *
from seed import *


def edits(): return [n.get("text") for n in nodes() if n.get("class") == "android.widget.EditText"]
def turn(n): sh(f"settings put system accelerometer_rotation 0; settings put system user_rotation {n}"); time.sleep(3)
def scroll_to(t, n=8):
    for _ in range(n):
        if t in words(): return True
        sh("input swipe 500 1500 500 900 300"); time.sleep(1)
    return False
def back(): sh("input keyevent 4"); time.sleep(1)


try:
    ready(); begin(sys.argv[1]); fill(); sh("logcat -b crash -c"); launch()
    # 최근에 간 곳
    tap("새로 적기"); tap("충전"); time.sleep(1); sh("input keyevent 111"); scroll_to("바다 충전소"); w = words(); expect("충전을 적을 때 최근에 간 곳 셋이 나온다", all(x in w for x in ("바다 충전소", "알뜰 충전소", "새길 충전소")) and "하늘 충전소" not in w and "새길 카센터" not in w); shot("60-recent"); tap("알뜰 충전소"); expect(f"누르면 칸에 들어간다 {edits()}", "알뜰 충전소" in edits()); shot("60-filled")
    turn(1)
    for _ in range(9):
        if "알뜰 충전소" in edits(): break
        sh("input swipe 1000 800 1000 350 300"); time.sleep(1)
    expect("돌려도 넣은 곳이 남는다", "알뜰 충전소" in edits()); shot("60-wide"); turn(0); back()
    if has("버리기"): tap("버리기")
    launch(); tap("새로 적기"); tap("정비"); time.sleep(1); sh("input keyevent 111"); expect("정비를 적을 때는 정비소가 나온다", scroll_to("새길 카센터") and not has("알뜰 충전소")); shot("61-care"); back()
    if has("버리기"): tap("버리기")
    # 돌려도 남는 작은 창
    launch(); tap("지금 숫자 적기"); typed(0, "42345"); turn(1); expect(f"돌려도 적던 숫자가 남는다 {edits()}", "42,345" in edits()); shot("62-wide"); turn(0); expect(f"다시 돌려도 남는다 {edits()}", "42,345" in edits()); sh("input keyevent 111"); tap("저장"); time.sleep(1); expect("적힌다", has("42,345"))
    # 전에 적은 주행거리 고치기
    tap("기록", last=True); time.sleep(1); tap("42,345 km"); time.sleep(1); shot("63-odo"); expect("전에 적은 주행거리가 열린다", has("주행거리 고치기")); typed(0, "1"); sh("input keyevent 123; for i in 1 2 3 4 5 6 7; do input keyevent 67; done; input text 42300; input keyevent 111"); time.sleep(1); print("      ", edits(), flush=True); tap("고친 내용 저장"); time.sleep(1); expect("고친 숫자가 보인다", has("42,300 km") and not has("42,345 km")); shot("63-fixed")
    # 카메라로 찍기. 사진은 갤러리에 남지 않는다.
    def media(): return sorted(set(re.findall(r"_display_name=([^\n,]+)", sh("content query --uri content://media/external/images/media --projection _display_name"))))
    was = media(); launch(); tap("새로 적기"); tap("충전"); time.sleep(1); sh("input keyevent 111"); tap("영수증 읽기"); tap("사진 찍기"); time.sleep(8); shot("64-camera")
    for _ in range(4):   # 처음 켠 카메라는 위치를 적을지 먼저 묻는다
        w = next((x for x in words() if x.lower() in ("next", "ok", "got it", "while using the app", "no thanks", "don’t allow", "don't allow", "deny")), None)
        if not w: break
        tap(w); time.sleep(2)
    hit = next((x for x in words() if re.search(r"(?i)shutter|take photo", x)), None); print("      ", words()[:20], flush=True); tap(hit); time.sleep(5); shot("64-taken"); hold = sh(f"ls -l {DATA}/cache/shot"); print("      ", hold.strip(), flush=True)
    done = next((x for x in words() if re.search(r"(?i)^done|^ok$|확인|완료", x)), None); tap(done); t = time.time()
    while time.time() - t < 60 and not (has("읽지 못") or has("찾지 못") or has("채웠어요") or has("흐리")): time.sleep(1)
    time.sleep(2); shot("64-read"); expect(f"카메라가 찍은 사진을 받아 읽어 본다 {[x for x in words() if '영수증' in x or '금액' in x]}", has("충전 적기") and (has("금액을 찾지 못했어요") or has("채웠어요"))); now = media(); expect(f"갤러리에 사진이 늘지 않는다 {[x for x in now if x not in was]}", now == was); left = sh(f"ls {DATA}/cache/shot").split(); expect(f"읽고 나면 지운다 {left}", left == [])
    back()
    if has("버리기"): tap("버리기")
    # 아주 큰 글자와 좁은 화면
    sh("settings put system font_scale 2.0; wm density 540"); time.sleep(4); launch(); time.sleep(2); shot("65-home"); tap("새로 적기"); shot("65-add"); tap("충전", last=True); time.sleep(1); sh("input keyevent 111"); shot("65-fuel"); ok = scroll_to("알뜰 충전소", 12); shot("65-recent"); expect("큰 글자에서도 최근에 간 곳이 보인다", ok); tap("알뜰 충전소"); expect("눌린다", "알뜰 충전소" in edits()); back()
    if has("버리기"): tap("버리기")
    sh("settings put system font_scale 1.0; wm density reset"); time.sleep(3)
    sh("cmd uimode night yes"); time.sleep(2); launch(); time.sleep(2); shot("66-dark-home"); tap("기록", last=True); time.sleep(1); shot("66-dark-records"); tap("정비", last=True); time.sleep(1); shot("66-dark-care"); tap("통계", last=True); time.sleep(1); shot("66-dark-stats"); sh("cmd uimode night no"); time.sleep(2)
    # 정비 알림만 꺼 두면 설정에서 말한다
    stop(); launch(); tap("설정"); time.sleep(1); shot("67-settings")
except Exception as e:
    shot("69-failed"); expect(f"끝까지 가기: {e}"[:600], False)
finally:
    sh("settings put system font_scale 1.0; wm density reset; cmd uimode night no"); finish()
