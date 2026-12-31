"""시험에 쓸 지어낸 주행 엑셀을 만든다. 인포카가 내보내는 표의 모양만 흉내 냈고, 값과 다닌 길은 모두 지어냈다.
python3 check/trips.py 폴더 [개수]   (xlwt 필요)

인포카 파일의 버릇도 흉내 낸다: 상세표의 시계는 아홉 시간 빠르고, 첫 줄은 위치까지 모두 0 이고, 읽히지 않는 값은 0 이고, 센서 값은 글자로 적힌다."""
import datetime as dt, math, os, random, sys
import xlwt

HEAD = ['시간', 'Lat.', 'Lon.', '차량 속도 센서', '엔진 회전수', '액셀러레이터 페달 위치 D', '연료 잔여량', '엔진 오일 온도', '엔진 냉각 온도', '외부 공기 온도', '제어 모듈 전압']
# 새만금 방조제를 따라가는 길. 아무도 다니지 않은 지어낸 주행이다.
WALL = [(35.9445, 126.5560), (35.9370, 126.5300), (35.9150, 126.5150), (35.8800, 126.4990), (35.8440, 126.4860), (35.8230, 126.4900), (35.7900, 126.5060), (35.7550, 126.5200), (35.7290, 126.5290), (35.7050, 126.5480), (35.6900, 126.5560)]


def when(t): return f"{t.year}. {t.month}. {t.day}. {'오전' if t.hour < 12 else '오후'} {(t.hour + 11) % 12 + 1}:{t.minute:02d}"
def span(m): return f"{m}분" if m < 60 else f"{m // 60}시간 {m % 60}분"
def far(a, b): return math.hypot((b[0] - a[0]) * 111.32, (b[1] - a[1]) * 111.32 * math.cos(math.radians(a[0])))


def around(r, km, home=(35.7900, 126.5900)):
    """길이가 대강 [km] 인, 네모난 동네 길"""
    p = [home]; left = km; h = r.choice([0, 90, 180, 270])
    while left > 0:
        d = min(left, r.uniform(.3, 1.6)); a = math.radians(h + r.uniform(-9, 9)); p.append((p[-1][0] + d * math.cos(a) / 111.32, p[-1][1] + d * math.sin(a) / 111.32 / math.cos(math.radians(p[-1][0])))); left -= d; h += r.choice([-90, 90, 0, 0])
    return p


def drive(way, r, top=90, stops=4):
    """길을 따라 1초씩 달린다. (위도, 경도, 시속) 의 목록"""
    legs = [far(a, b) for a, b in zip(way, way[1:])]; total = sum(legs); halt = sorted(r.uniform(.04, .96) * total for _ in range(stops)); out = []; at = 0.0; v = 0.0; wait = 6; aim = top * .7
    while at < total and len(out) < 20000:
        x = at; i = 0
        while i < len(legs) - 1 and x > legs[i]: x -= legs[i]; i += 1
        k = min(1, x / max(legs[i], 1e-9)); a, b = way[i], way[i + 1]; out.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k, int(v)))
        if wait > 0: wait -= 1; v = 0; continue
        if r.random() < .02: aim = r.uniform(.45, 1) * top
        near = min([halt[0]] if halt else [total], default=total) - at; brake = math.sqrt(max(0, near) * 1000 * 2 * 2.0) * 3.6
        v = max(3, min(v + 5, aim + r.uniform(-2, 2), brake)); at += v / 3600
        if halt and at >= halt[0] - .004: halt.pop(0); wait = r.randint(12, 95)
    return out + [(way[-1][0], way[-1][1], 0)] * 5


def make(path, start, minutes, km, eff, idle=.15, temp=3.0, text=False, secret='가나동 1번지', points=None, sheet=None):
    """[points] 를 주면 그 길을, 아니면 한자리에서 값만 되풀이한다."""
    b = xlwt.Workbook(encoding='utf-8'); s = b.add_sheet('주행 정보'); v = (lambda x: str(x)) if text else (lambda x: x)
    if points: minutes = max(1, round(len(points) / 60)); km = sum(p[2] for p in points) / 3600
    s.write(0, 0, '주행 정보')
    for c, x in enumerate(['출발지', secret, '도착지', secret + ' 뒤']): s.write(1, c, x)
    for c, x in enumerate(['출발 시각', when(start), '도착 시각', when(start + dt.timedelta(minutes=minutes))]): s.write(2, c, x)
    for c, x in enumerate(['주행 시간', span(minutes), '주행 거리', v(round(km, 2))]): s.write(3, c, x)
    s.write(5, 0, '종합 데이터')
    for c, (k, x) in enumerate(zip(['안전 점수', '경제 점수', '연비', '연료 소모량'], [80.0, 90.0, round(eff, 1), round(km / eff, 2)])): s.write(6, c, k); s.write(7, c, v(x))
    for c, (k, x) in enumerate(zip(['급감속', '급가속', '과속', '최고 냉각수 온도'], [0, 1, 0, 88.0])): s.write(9, c, k); s.write(10, c, v(x))
    for c, (k, x) in enumerate(zip(['평균 속도', '최고 속도', '평균 RPM', '최고 RPM'], [round(km * 60 / minutes, 2), 81.0, 1252.96, 2052.25])): s.write(12, c, k); s.write(13, c, v(x))
    d = b.add_sheet('주행 상세'); d.write(0, 0, '주행 상세')
    for c, h in enumerate(HEAD): d.write(1, c, h)
    rows = points or [(11.111, 22.222, 0 if (i % 100) < idle * 100 else 40) for i in range(minutes * 60)]
    for i, (la, lo, sp) in enumerate(rows):
        t = (start + dt.timedelta(hours=9, seconds=i)).strftime('%H:%M:%S')
        # 시동 직후 몇 초는 센서가 아직 답하지 않는다.
        row = [0] * 10 if i == 0 else [la, lo, str(float(sp)), '800.0' if sp == 0 else '1500.0', '12.5', 0, 0, 0 if i < 8 else str(float(round(min(86, 18 + i / 9)))), 0 if i < 5 else str(float(temp)), '14.1']
        for c, x in enumerate([t] + row): d.write(i + 2, c, x)
    b.save(path)


if __name__ == '__main__':
    out = sys.argv[1]; n = int(sys.argv[2]) if len(sys.argv) > 2 else 12; os.makedirs(out, exist_ok=True); r = random.Random(4); day = dt.datetime.now().replace(hour=7, minute=36, second=0, microsecond=0)
    for i in range(n):
        at = day - dt.timedelta(days=(n - i + 1) // 2, hours=0 if i % 2 else -11)
        way = WALL if i == n - 1 else around(r, r.choice([4.2, 5.1, 6.8, 19]))
        make(os.path.join(out, f'trip-{i:02d}.xls'), at + dt.timedelta(seconds=32), 0, 0, 15 + r.random() * 4, points=drive(way, r, 95 if way is WALL else 55, 5))
