#!/usr/bin/env python3
"""새로 깐 차곡에서 와이파이를 끄고, 허락했을 때만 모바일 데이터로 새 판을 받는지 본다."""
from hand import *
import update_check

try:
    ready(); begin("new.apk"); update_check.cell(sys.modules["__main__"], "99.apk")
except Exception as e:
    shot("99-failed"); expect(f"끝까지 가기: {e}", False)
finally:
    finish()
