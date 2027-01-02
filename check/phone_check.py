#!/usr/bin/env python3
"""가상 폰에서 차곡을 처음부터 눌러 본다.
1.0 을 깔아 기록을 적고, 1.1, 1.6 과 지금 버전을 차례로 덮어 기록이 남는지 본 뒤, 앱을 껐다 켜기, 사진, 재부팅을 보고, 지우고 처음부터 다시 켠다.
사용법: prepare.py 가 만든 설치 파일이 있는 폴더에서 python3 check/phone_check.py
앱을 지웠다 까는 시험이라 실제로 쓰는 폰에서는 돌리지 않는다."""
from hand import *

old, mid, prev, new = "old.apk", "mid.apk", "prev.apk", "new.apk"


def swiping():
    """기록 탭에서 옆으로 밀어 갈래를 넘긴다. 주유 기록만 있는 차에서 부른다."""
    tap("기록", last=True); time.sleep(1); size = re.findall(r"\d+", sh("wm size")); w, h = int(size[-2]), int(size[-1]); y = h // 2
    def at(): return next((n.get("text") for n in nodes() if n.get("selected") == "true" and n.get("text") in ("전체", "주유", "정비", "그 밖에") and int(re.findall(r"\d+", n.get("bounds"))[1]) < h // 3), "")
    def swipe(a, b, ms=180, y2=None): sh(f"input swipe {int(w * a)} {y} {int(w * b)} {y2 or y} {ms}"); time.sleep(1)
    if at() != "전체": tap("전체")
    swipe(.8, .2); expect(f"왼쪽으로 밀면 다음 갈래로 넘어간다 {at()}", at() == "주유"); swipe(.8, .2); expect(f"없는 갈래는 없다고 말한다 {at()}", at() == "정비" and has("아직 정비 기록이 없어요"))
    sh(f"input motionevent DOWN {int(w * .3)} {y}"); [sh(f"input motionevent MOVE {int(w * x / 100)} {y}") for x in (36, 45, 55, 65, 76)]; shot("23-swipe"); sh(f"input motionevent UP {int(w * .76)} {y}"); time.sleep(1); expect(f"손을 따라 움직이다 놓으면 넘어간다 {at()}", at() == "주유")
    swipe(.5, .44, 700); expect("조금 밀다 말면 제자리", at() == "주유"); swipe(.5, .45, 250, h // 4); expect("위아래로 넘기면 갈래는 그대로다", at() == "주유")
    swipe(.2, .8); expect(f"오른쪽으로 밀면 돌아온다 {at()}", at() == "전체"); swipe(.2, .8); expect("첫 갈래에서는 더 가지 않는다", at() == "전체" and has("기록 찾기")); shot("23-swiped")


def updating():
    """98, 99 판과 남의 열쇠로 서명한 99 판을 같은 폴더에서 찾아 업데이트를 겪어 본다."""
    import update_check
    adb("root", check=False); time.sleep(3); adb("wait-for-device")   # 껐다 켜면 풀린다. 시계를 돌리고 받은 파일을 보는 데 쓴다.
    update_check.run(sys.modules["__main__"], int(re.search(r"versionCode=(\d+)", sh(f"dumpsys package {PKG}"))[1]), "98.apk", "99.apk", "fake.apk")


def cell():
    """새로 깐 차곡에서 와이파이 없이 받기를 겪어 본다."""
    import update_check
    update_check.cell(sys.modules["__main__"], "99.apk")


def fresh():
    adb("uninstall", PKG, check=False); adb("install", new); launch()


try:
    adb("wait-for-device")
    adb("root", check=False); time.sleep(3); adb("wait-for-device")
    # 막 켠 가상 폰의 다른 앱이 멈췄다는 창이 화면을 가린다. 창만 숨기고, 우리 앱이 멈췄는지는 끝에서 기록으로 본다.
    sh("settings put global hide_error_dialogs 1; settings put global auto_time 0; settings put global auto_time_zone 0; cmd alarm set-timezone Asia/Seoul; cmd locale set-app-locales " + PKG + " --locales ko-KR")
    adb("uninstall", PKG, check=False)
    adb("logcat", "-c", check=False)
    adb("install", old)
    launch()
    expect("처음 켜면 차를 묻는다", has("어떤 차인가요?")); shot("01-first")
    typed(0, "Avante"); shot("02-keyboard"); sh("input keyevent 111"); tap("다음")
    typed(0, "48230"); expect("쉼표가 들어간다", has("48,230")); shot("03-odo"); sh("input keyevent 111"); tap("다음")
    tap("막히는 길 위주"); tap("다음")
    typed(0, "41000"); sh("input keyevent 111"); tap("시작하기"); time.sleep(1); shot("04-ask")
    expect("알림이 왜 필요한지 먼저 말한다", has("때가 되면 알려 드릴까요?")); tap("알림 받기"); time.sleep(1)
    for w in ("허용", "Allow"):
        if w in words():
            tap(w); break
    shot("05-home"); expect("엔진오일까지 270 km", has("270 km"))

    tap("새로 적기"); shot("06-add"); tap("주유"); time.sleep(1); typed(0, "48300"); sh("input keyevent 111")
    typed(1, "60000"); typed(2, "1650"); expect("양이 계산된다", has("36.36")); shot("07-fuel"); sh("input keyevent 111"); tap("저장"); time.sleep(1)
    expect("주유가 적혔다", has("60,000원")); shot("08-home2")
    for n, t in (("09-records", "기록"), ("10-care", "정비"), ("11-stats", "통계")):
        tap(t, last=True); shot(n)
    tap("홈", last=True); tap("설정"); shot("12-settings"); sh("input keyevent 4"); time.sleep(1)

    sh("cmd uimode night yes"); time.sleep(3); shot("13-dark"); sh("cmd uimode night no"); time.sleep(3)
    sh("settings put system user_rotation 1; settings put system accelerometer_rotation 0"); time.sleep(3); shot("14-wide"); expect("가로로 돌려도 산다", has("엔진오일")); sh("settings put system user_rotation 0"); time.sleep(3)

    alarms = sh("dumpsys alarm"); expect("하루 한 번 알림이 예약돼 있다", PKG in alarms and "DailyReceiver" in alarms)
    sh("input keyevent 3"); sh(f"am broadcast -n {PKG}/.remind.DailyReceiver"); time.sleep(4)
    n = sh("dumpsys notification --noredact"); expect("엔진오일 알림이 뜬다", "엔진오일 교체, 약" in n)
    sh("cmd statusbar expand-notifications"); time.sleep(2); shot("15-notification"); sh("cmd statusbar collapse")

    adb("install", "-r", mid); time.sleep(2)
    expect("업데이트하면 알림이 다시 예약된다", "DailyReceiver" in sh("dumpsys alarm")); launch()
    expect("업데이트 뒤에도 기록이 남는다", has("Avante") and has("60,000원")); shot("16-updated")
    expect("1.0 에서 올라오면 차종을 묻는다", has("어떤 차인지 알려 주세요")); tap("차종 고르기")
    tap("포드"); tap("포커스"); tap("2.0 디젤(TDCi)"); typed(0, "2014"); expect("연식에 쉼표가 없다", "2014" in words()); shot("17-pick"); sh("input keyevent 111")
    tap("이 차로 맞추기"); time.sleep(1); shot("18-focus")
    expect("그 차의 가혹 주기 10,000 km 로 다시 센다", has("2,700 km")); expect("타이밍벨트를 확인하라고 한다", has("타이밍벨트, 바꾼 적 있나요?")); expect("기록은 그대로", has("60,000원") or has("48,300"))
    tap("보증, 리콜, 자주 말하는 문제"); time.sleep(1); expect("보증과 리콜 화면이 열린다", has("포드 포커스 2.0 디젤(TDCi)") and has("남은 보증")); shot("19-info"); sh("input swipe 500 1800 500 500 400"); time.sleep(1); shot("20-info2"); sh("input keyevent 4"); time.sleep(1)
    adb("install", "-r", prev); time.sleep(2); launch(); expect("1.6 이 뜬다", has("Avante")); adb("install", "-r", new); time.sleep(2); launch()
    expect("1.1 과 1.6 위에 덮어도 차와 기록이 남는다", has("Avante") and has("2,700 km") and has("타이밍벨트, 바꾼 적 있나요?")); shot("21-now")
    tap("정비", last=True); shot("21-care"); tap("나머지", contains=True); tap("자동변속기 오일"); expect("가혹 조건에서도 포커스의 60,000 km", has("60,000 km") and not has("100,000 km")); shot("22-atf"); sh("input keyevent 4"); time.sleep(1); tap("통계", last=True); shot("22-stats"); tap("홈", last=True)

    tap("지금 숫자 적기"); typed(0, "483500"); sh("input keyevent 111"); tap("저장"); expect("0 을 하나 더 적으면 묻는다", has("나 늘었어요")); shot("22-leap")
    if has("주행거리 적기"):
        sh("input keyevent 4"); time.sleep(1)

    # 적다가 다른 앱으로 간 사이 안드로이드가 앱을 끄는 일. 돌아왔을 때 칸마다 제 숫자가 있어야 한다.
    tap("새로 적기"); tap("그 밖의 지출"); time.sleep(1); sh("input keyevent 4"); time.sleep(1)
    tap("새로 적기"); tap("주유"); time.sleep(1); typed(0, "48900"); sh("input keyevent 111"); typed(1, "50000"); typed(2, "1650"); sh("input keyevent 111"); time.sleep(1)
    sh("input keyevent 3"); time.sleep(3); was = sh("pidof " + PKG).strip(); sh("am kill " + PKG); time.sleep(3); dead = sh("pidof " + PKG).strip() == ""
    sh(f"monkey -p {PKG} -c android.intent.category.LAUNCHER 1"); time.sleep(4)
    now = [n.get("text") for n in nodes() if n.get("class") == "android.widget.EditText"]; shot("22-killed")
    expect(f"앱이 꺼졌다 켜져도 숫자가 제자리에 있다 (꺼짐 {dead}, {was} → {sh('pidof ' + PKG).strip()}) {now[:4]}", dead and now[:4] == ["48,900", "50,000", "1,650", "30.3"])

    # 사진 붙이기. 폰의 사진 고르는 창은 버전마다 달라, 고르지 못하면 이 시험만 실패로 적고 넘어간다.
    try:
        from PIL import Image
        Image.new("RGB", (3000, 2000), (180, 90, 40)).save("/tmp/bill.jpg"); adb("push", "/tmp/bill.jpg", "/sdcard/Pictures/bill.jpg")
        sh("content call --uri content://media --method scan_volume --arg external_primary"); time.sleep(3)
        tap("사진 붙이기"); time.sleep(4); shot("22-picker")
        pic = [n for n in nodes() if re.search(r"(?i)photo taken|촬영한 사진|사진.*촬영|media item", n.get("content-desc") or "")]
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", pic[0].get("bounds"))); sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}"); time.sleep(2); shot("22-picked")
        for n in nodes():
            if re.match(r"(?i)(add|done|추가|완료)", n.get("text") or n.get("content-desc") or ""):
                x1, y1, x2, y2 = map(int, re.findall(r"\d+", n.get("bounds"))); sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}"); break
        time.sleep(3); sh("input swipe 500 1500 500 700 400"); time.sleep(1); expect("고른 사진이 붙는다", has("붙인 사진")); shot("22-photo")
    except Exception as e:
        expect(f"사진 고르기: {e} {words()[:20]}", False)
        if not has("주유 적기"):
            sh("input keyevent 4"); time.sleep(1)
    tap("저장"); time.sleep(1); tap("기록", last=True); expect("이어서 저장된다", has("50,000원")); tap("50,000원"); time.sleep(1); sh("input swipe 500 1500 500 700 400"); time.sleep(1); expect("저장한 기록을 다시 열면 사진이 있다", has("붙인 사진")); shot("22-saved"); sh("input keyevent 4"); time.sleep(1); tap("홈", last=True)
    swiping()
    # 영수증. 지어낸 사진을 넣고 진짜 안드로이드에서 읽는다. 사진 고르는 창은 새 사진을 맨 앞에 둔다.
    def pick(n):
        sh("rm -f /sdcard/Pictures/*.jpg"); adb("push", f"{HERE}/../samples/{n}.jpg", f"/sdcard/Pictures/{n}.jpg"); sh("content call --uri content://media --method scan_volume --arg external_primary"); time.sleep(3)
        tap("찍어 둔 사진 고르기"); time.sleep(4)
        pic = [n for n in nodes() if re.search(r"(?i)photo taken|media item", n.get("content-desc") or "")]
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", pic[0].get("bounds"))); sh(f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}"); t = time.time(); time.sleep(2)
        while time.time() - t < 90 and not has("영수증에서") and not has("확실하지 않아요"):
            time.sleep(1)
        return round(time.time() - t)
    fields = lambda: [n.get("text") for n in nodes() if n.get("class") == "android.widget.EditText"]
    try:
        tap("새로 적기"); tap("주유"); time.sleep(1); sh("input keyevent 111"); tap("영수증 읽기"); shot("24-scan")
        s = pick("005"); shot("24-read"); f = fields(); expect(f"기울고 구겨진 영수증을 읽는다 ({s}초) {f[:4]}", f[1:4] == ["70,000", "1,735", "40.346"] and has("2026년 5월 19일"))
        tap("영수증 읽기"); s = pick("001"); shot("24-side"); f = fields(); expect(f"옆으로 누운 영수증도 읽는다 ({s}초) {f[:4]}", f[1:4] == ["69,245", "1,899", "36.464"] and has("2025년 4월 24일"))
        expect("찍은 자리에서 확인하라고 알린다", has("맞는지 확인해 주세요"))
        tap("영수증 읽기"); tap("사진 찍기"); time.sleep(6); shot("24-camera"); top = sh("dumpsys activity activities | grep -m1 topResumedActivity"); expect(f"카메라가 열린다 {top.strip()[-70:]}", PKG not in top and "launcher" not in top.lower())
        for _ in range(3):
            if not has("주유 적기"):
                sh("input keyevent 4"); time.sleep(2)
        left = sh("content query --uri content://media/external/images/media --projection _display_name"); expect("찍다 그만두면 빈 사진을 남기지 않는다", has("주유 적기") and "차곡" not in left)
        sh("input keyevent 4"); time.sleep(1)
        if has("버리기"):
            tap("버리기")
    except Exception as e:
        expect(f"영수증: {e} {words()[:20]}", False); shot("24-failed"); launch()
    # 옛 한글(cp949)로 저장된 공공데이터 파일을 폰의 파일 고르는 창으로 넣는다.
    try:
        open("/tmp/recall-new.csv", "wb").write("제작자,차명,생산기간(부터),생산기간(까지),리콜개시일,리콜사유\r\n포드,Focus,2013-11-01,2014-12-31,2026-03-02,시험용 사유입니다㈜\r\n".encode("cp949")); adb("push", "/tmp/recall-new.csv", "/sdcard/Download/recall-new.csv"); sh("content call --uri content://media --method scan_volume --arg external_primary"); time.sleep(2)
        tap("홈", last=True); tap("설정")
        for _ in range(8):
            if has("차종과 리콜 자료"):
                break
            sh("input swipe 500 1700 500 700 300"); time.sleep(1)
        tap("차종과 리콜 자료"); time.sleep(1); shot("25-data"); tap("받은 파일 넣기"); time.sleep(4); shot("25-files")
        if not has("recall-new"):
            tap("Show roots"); tap("Downloads", last=True); time.sleep(2)
        tap("recall-new.csv", contains=True); time.sleep(3); shot("25-ask"); expect("넣기 전에 내용을 보여 준다", has("2026년 3월 2일")); tap("넣기"); time.sleep(2); tap("차종과 리콜 자료"); time.sleep(1); expect("받은 리콜 파일이 들어간다", has("1,046건")); shot("25-set"); sh("input keyevent 4"); time.sleep(1); sh("input keyevent 4"); time.sleep(1)
        tap("홈", last=True); tap("보증, 리콜, 자주 말하는 문제"); time.sleep(1)
        for _ in range(8):
            if has("시험용 사유입니다㈜"):
                break
            sh("input swipe 500 1700 500 700 300"); time.sleep(1)
        expect("넣은 리콜이 이 차에 보인다", has("시험용 사유입니다㈜")); shot("25-info"); sh("input keyevent 4"); time.sleep(1)
    except Exception as e:
        expect(f"자료 파일: {e} {words()[:20]}", False); shot("25-failed"); launch()

    # 지어낸 주행 엑셀을 폴더째 골라 넣고, 파일 앱의 공유로도 보낸다.
    try:
        import trips
        subprocess.run([sys.executable, trips.__file__, "/tmp/trips", "12"], check=True); sh("mkdir -p /sdcard/Download/trips"); adb("push", "/tmp/trips/.", "/sdcard/Download/trips/"); sh("content call --uri content://media --method scan_volume --arg external_primary"); time.sleep(3)
        launch(); tap("홈", last=True); tap("설정"); tap("주행일지"); time.sleep(1); shot("26-empty")

        def folder():
            if not has("trips"):
                tap("Show roots"); tap("Downloads", last=True); time.sleep(2)
            if not has("trip-00"):
                tap("trips"); time.sleep(2)

        def choose():
            time.sleep(4); folder(); n = [n for n in nodes() if (n.get("text") or "").startswith("trip-")][0]; x1, y1, x2, y2 = map(int, re.findall(r"\d+", n.get("bounds"))); x, y = (x1 + x2) // 2, (y1 + y2) // 2
            sh(f"input swipe {x} {y} {x} {y} 900"); time.sleep(1); shot("26-files")
            if not has("Select all"):
                tap("More options")
            tap("Select all"); time.sleep(1); tap(next(w for w in words() if w.lower() in ("select", "open"))); t = time.time()
            while time.time() - t < 90 and (has("읽고 있어요") or not (has("넣을까요") or has("넣은 주행"))):
                time.sleep(1)
            return round(time.time() - t)
        tap("주행 파일 고르기"); s = choose(); shot("26-ask"); expect(f"주행 파일 12개를 한꺼번에 읽는다 ({s}초)", has("주행 12번을 넣을까요?")); tap("넣기"); time.sleep(1); shot("26-log")
        expect("짧은 거리가 많다고 말한다", has("가혹 조건으로 타고 있어요") and has("16 km 미만"))
        # 바다 위 방조제를 따라가는 지어낸 주행을 다시 본다. 지도는 한두 화면만 보통 쓰듯 연다.
        tap("모두 보기"); time.sleep(1); shot("28-list"); expect("모든 주행에 총거리와 총시간이 있다", has("달린 거리") and has("달린 시간") and has("주행 12번"))
        far = max((w for w in words() if re.search(r", [0-9.]+ km$", w)), key=lambda w: float(re.search(r"([0-9.]+) km$", w)[1])); tap(far); time.sleep(8); shot("28-trip")
        expect("지도에 출처가 보인다", has("© OpenStreetMap 기여자")); expect("지도 그림을 받았다", not has("지도를 받지 못해"))
        def now(): return next(w for w in words() if re.fullmatch(r"오[전후] \d+:\d\d:\d\d", w))
        t0 = now(); x1, y1, x2, y2 = map(int, re.findall(r"\d+", [n for n in nodes() if n.get("content-desc") == "다시 보기"][0].get("bounds"))); at = f"input tap {(x1 + x2) // 2} {(y1 + y2) // 2}"
        # 움직이는 동안에는 화면의 글을 읽지 못한다. 같은 자리를 다시 눌러 멈춘 뒤에 읽는다.
        sh(at); time.sleep(4); shot("28-play"); sh(at); time.sleep(1); t1 = now(); expect(f"다시 보기를 누르면 시각이 흐르고 다시 누르면 멈춘다 {t0} → {t1}", t0 != t1 and has("다시 보기") and now() == t1)
        x1, y1, x2, y2 = map(int, re.findall(r"\d+", [n for n in nodes() if n.get("content-desc") == "주행 시각"][0].get("bounds"))); y = (y1 + y2) // 2; sh(f"input swipe {x1 + 60} {y} {(x1 + x2) // 2} {y} 600"); time.sleep(1); t2 = now(); expect(f"막대를 밀면 시각이 옮겨 간다 {t2}", t2 not in (t0, t1)); shot("28-slide")
        sh("cmd uimode night yes"); time.sleep(6); expect("어둡게 바뀌어도 보던 순간에 머문다", now() == t2); shot("28-dark"); sh("cmd uimode night no"); time.sleep(2)
        sh("input swipe 500 1800 500 700 300"); time.sleep(1); shot("28-graph"); sh("input keyevent 4"); time.sleep(1); sh("input keyevent 4"); time.sleep(1)
        sh("input swipe 500 700 500 2000 200; input swipe 500 700 500 2000 200"); time.sleep(1)
        tap("주행 파일 넣기"); choose(); expect("같은 파일을 또 골라도 다시 세지 않는다", has("12번 가운데") and not has("넣을까요")); shot("26-again")
        sh("input keyevent 4"); time.sleep(1); sh("input keyevent 4"); time.sleep(1); tap("홈", last=True); sh("input swipe 500 1700 500 500 300"); time.sleep(1); shot("26-home"); expect("홈에 주행일지가 보인다", has("주행일지"))
        # 인포카가 어떤 형식으로 넘길지 몰라, 옛 엑셀, 새 엑셀, 형식을 밝히지 않은 파일, 엉뚱한 파일을 차례로 보낸다.
        def one(day):
            trips.make("/tmp/s.xls", __import__("datetime").datetime(2026, 1, day, 9, 0), 20, 12.3, 15); return open("/tmp/s.xls", "rb").read()
        xlsx = open(f"{HERE}/../samples/one.xlsx", "rb").read()
        sh("mkdir -p /sdcard/Download/send")
        for n, b in (("a-old.xls", one(5)), ("b-new.xlsx", xlsx), ("c-plain", one(6)), ("d-wrong", b"not a log" * 50), ("e-tap.xls", one(7))):
            open("/tmp/" + n, "wb").write(b); adb("push", "/tmp/" + n, "/sdcard/Download/send/" + n)
        sh("content call --uri content://media --method scan_volume --arg external_primary"); time.sleep(3)

        def spot(n):
            sh("am force-stop com.google.android.documentsui; am force-stop com.android.documentsui; am start -a android.intent.action.VIEW -t vnd.android.document/root -d content://com.android.providers.downloads.documents/root/downloads"); time.sleep(4)
            if not has("send"):
                tap("Show roots"); tap("Downloads", last=True); time.sleep(2)
            tap("send"); time.sleep(2)
            if not has(n):
                sh("input swipe 500 1700 500 900 300"); time.sleep(1)
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", [v for v in nodes() if v.get("text") == n][0].get("bounds"))); return (x1 + x2) // 2, (y1 + y2) // 2

        def send(n):
            x, y = spot(n); sh(f"input swipe {x} {y} {x} {y} 900"); time.sleep(1); tap("Share"); time.sleep(3); shot("27-" + n[0]); tap("차곡", last=True); time.sleep(4)
        for n, what in (("a-old.xls", "옛 엑셀"), ("b-new.xlsx", "새 엑셀"), ("c-plain", "형식을 밝히지 않은 파일")):
            send(n); expect(f"파일 앱에서 공유한 {what}을 받는다", has("주행 1번을 넣을까요?")); shot("27-" + n[0] + "2"); tap("넣기"); time.sleep(1)
        send("d-wrong"); shot("27-d2"); expect("주행 파일이 아니면 까닭을 말한다", has("인포카에서 내보낸 주행 엑셀이 아니에요")); tap("닫기", last=True); time.sleep(3); top = sh("dumpsys activity activities | grep -m1 topResumedActivity"); expect(f"닫으면 보낸 앱으로 돌아간다 {top.strip()[-60:]}", PKG not in top)
        x, y = spot("e-tap.xls"); sh(f"input tap {x} {y}"); time.sleep(4); shot("27-e")
        if has("Just once") or has("Always"):
            tap("차곡"); time.sleep(1)
            if has("Just once"):
                tap("Just once")
            time.sleep(3)
        expect("파일을 눌러 열어도 받는다", has("주행 1번을 넣을까요?")); tap("넣기"); time.sleep(1); launch()
    except Exception as e:
        expect(f"주행일지: {e} {words()[:25]}", False); shot("26-failed"); launch()

    # 알림 시각을 지나 켜진 폰이 그날 것을 챙기는지 보려고, 오늘 살핀 표시를 지우고 시각을 0시로 옮긴다.
    prefs = f"/data/data/{PKG}/shared_prefs/chagok.xml"; sh(f"am force-stop {PKG}"); sh(f"sed -i '/checked_on/d;/remind_at/d' {prefs}"); sh(f"sed -i 's|</map>|<int name=\"remind_at\" value=\"0\" /></map>|' {prefs}"); launch(); time.sleep(3)
    expect("알림 시각을 놓친 날도 앱을 켜면 살핀다", "checked_on" in sh("cat " + prefs)); tap("홈", last=True)

    expect("껐다 켜기 전까지 죽은 적이 없다", no_crash())   # 껐다 켜면 그 기록이 지워진다
    sh("reboot"); time.sleep(20); adb("wait-for-device")
    for _ in range(60):
        if sh("getprop sys.boot_completed").strip() == "1":
            break
        time.sleep(3)
    # 켜진 뒤 앱들에게 차례로 알리느라 느린 가상 폰에서는 몇 분 걸린다. 앱을 열지 않고 기다린다.
    t0 = time.time(); again = False
    while time.time() - t0 < 300 and not again:
        time.sleep(10); again = "DailyReceiver" in sh("dumpsys alarm")
    print(f"      켜지고 {int(time.time() - t0)}초", flush=True)
    if not again:
        print("\n".join(l for l in sh("dumpsys activity broadcasts").splitlines() if "BOOT_COMPLETED" in l or PKG in l)[:3000], flush=True)
    expect("폰을 껐다 켜도 알림이 예약된다", again); sh("input keyevent 82"); launch(); expect("껐다 켜도 기록이 남는다", has("Avante")); shot("23-rebooted")
    if os.path.exists("98.apk"):
        updating(); expect("두 번 업데이트해도 기록이 남는다", has("Avante")); tap("기록", last=True); expect("적어 둔 주유가 그대로다", has("60,000원"))

    adb("uninstall", PKG); adb("install", new); launch()
    expect("지금 버전을 처음 켜면 차종부터 묻는다", has("어떤 차를 타세요?")); shot("30-first"); tap("기아"); shot("31-models"); tap("EV6"); shot("32-ev6"); sh("input keyevent 111"); tap("다음")
    typed(0, "41000"); sh("input keyevent 111"); tap("다음"); shot("33-severe"); tap("시작하기"); time.sleep(1)   # 전기차에는 엔진오일을 묻는 단계가 없다
    if has("나중에"):
        tap("나중에")
    shot("35-ev-home"); tap("정비", last=True); expect("전기차에는 엔진오일이 없다", "엔진오일" not in words() and has("기아 EV6 전기")); shot("36-ev-care")
    if os.path.exists("99.apk"):
        cell()
except Exception as e:
    shot("99-failed"); expect(f"끝까지 가기: {e}", False)
finally:
    finish()
