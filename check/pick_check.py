#!/usr/bin/env python3
"""사진과 파일을 고르는 창이 열리고 돌아오는지 본다. 꺼지면 까닭을 기록에 남긴다.
사용법: pick_check.py <APK>…"""
from hand import *


def crashes(): print("\n".join(sh("logcat -d -b crash").splitlines()[-60:]), flush=True)
def pid(): return sh(f"pidof {PKG}").strip()
def top(): return sh("dumpsys activity activities | grep -m1 topResumedActivity").strip()[-90:]


ready(); adb("push", f"{HERE}/../samples/005.jpg", "/sdcard/Pictures/005.jpg"); sh("echo a,b > /sdcard/Download/some.csv; content call --uri content://media --method scan_volume --arg external_primary"); time.sleep(4)
for apk in sys.argv[1:]:
    for k in range(3):
        try:
            begin(apk); sh("logcat -c; logcat -b crash -c")
            for name, way in (("사진", ("새로 적기", "정비", "영수증 읽기", "찍어 둔 사진 고르기")), ("파일", ("설정", "차종과 리콜 자료", "받은 파일 넣기"))):
                for w in way:
                    if w == "정비": time.sleep(1); print("      ", words()[:30], flush=True)
                    tap(w, last=w == "정비" and False)
                    if w == "정비": time.sleep(1); sh("input keyevent 111")
                time.sleep(4); t = top(); shot(f"60-{apk[:6]}-{k}-{name}"); expect(f"{apk} {k} {name} 고르는 창이 열린다 {t} pid {pid()}", PKG not in t)
                if PKG in t: crashes(); print(sh(f"logcat -d -v time | grep -E 'chagok|AndroidRuntime|DEBUG|photopicker|documentsui|PhotoPicker|ActivityTaskManager' | cut -c1-260 | tail -60"), flush=True)
                for _ in range(3):
                    if PKG not in top(): sh("input keyevent 4"); time.sleep(1.5)
                launch(); [sh("input keyevent 4") or time.sleep(1) for _ in range(0 if has("정비까지") or has("홈") else 1)]
                if has("버리기"): tap("버리기")
                launch()
        except Exception as e:
            shot(f"69-{apk[:6]}-{k}"); expect(f"{apk} {k} {e}"[:600], False); crashes()
finish()
