"""가상 폰 안의 차곡 자료를 꺼내 견주고, 지어낸 기록을 채워 넣는다. root 인 가상 폰에서만 된다."""
import random, sqlite3, tempfile, zlib
from hand import *

DATA = f"/data/data/{PKG}"; EPOCH = __import__("datetime").date(1970, 1, 1); TABLES = ("car", "item", "rec", "rec_item", "photo", "trip")


def stop(): sh(f"am force-stop {PKG}"); time.sleep(1)
def today(): return (__import__("datetime").date.fromisoformat(sh("date +%F").strip()) - EPOCH).days
def journal(): b = adb("exec-out", f"head -c 20 {DATA}/databases/chagok.db", binary=True); return {1: "한 파일", 2: "WAL"}.get(b[18], b[18:20]), sh(f"ls {DATA}/databases").split()
def pull():
    """DB 를 옆 파일(-wal, -journal)까지 꺼낸다. 앱이 멈춘 뒤에 부른다."""
    d = tempfile.mkdtemp()
    for f in sh(f"ls {DATA}/databases").split():
        if f.startswith("chagok.db"): open(f"{d}/{f}", "wb").write(adb("exec-out", f"cat {DATA}/databases/{f}", binary=True))
    return d + "/chagok.db"
def rows():
    """옛 판에는 없던 표와 칸이 있다. 줄마다 칸 이름을 함께 둔다."""
    c = sqlite3.connect(pull()); c.row_factory = sqlite3.Row; has = {x[0] for x in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    out = {t: sorted((dict(x) for x in c.execute(f"SELECT * FROM {t}")), key=repr) for t in TABLES if t in has}; c.close(); return out
def files(d): return sorted(tuple(l.split()) for l in sh(f"cd {DATA}/files/{d} && md5sum * 2>/dev/null").splitlines() if l.strip())
def all_of(): return rows() | {d: files(d) for d in ("photos", "tracks")}
def differ(a, b):
    """[a] 에 있던 것이 [b] 에 그대로 있는지. 새로 생긴 칸은 보지 않는다. 같으면 비어 있다."""
    out = {}
    for k in a:
        cols = a[k][0].keys() if a[k] and isinstance(a[k][0], dict) else None; y = [{c: x[c] for c in cols} for x in b[k]] if cols else b[k]
        if sorted(a[k], key=repr) != sorted(y, key=repr): out[k] = (len(a[k]), len(y), [x for x in a[k] if x not in y][:2], [x for x in y if x not in a[k]][:2])
    return out


def track(n, r):
    """앱이 쓰는 경로 파일의 꼴. 바다 위의 지어낸 점들이다."""
    def enc(v):
        x = ((v << 1) ^ (v >> 31)) & 0xffffffff; o = bytearray()
        while x & ~0x7f: o.append(x & 0x7f | 0x80); x >>= 7
        o.append(x); return bytes(o)
    def row(a):
        was = 0; o = b""
        for v in a: o += enc(v - was); was = v
        return o
    la, lo = 3580000, 12650000; lat, lon = [], []
    for _ in range(n): la += r.randint(-9, 12); lo += r.randint(-9, 12); lat.append(la); lon.append(lo)
    return b"CGT1" + zlib.compress(bytes([7]) + enc(n) + bytes([1]) + row(range(0, n * 5, 5)) + row(lat) + row(lon) + row([r.randint(0, 80) for _ in range(n)]), 9)


def fill():
    """주유 24, 정비 3, 지출 2, 주행거리 2, 사진 5, 주행 12(경로까지)를 넣는다."""
    from PIL import Image
    stop(); r = random.Random(11); f = pull(); c = sqlite3.connect(f); c.execute("PRAGMA wal_checkpoint(TRUNCATE)"); t = today(); car = c.execute("SELECT id FROM car").fetchone()[0]; items = [x[0] for x in c.execute("SELECT id FROM item ORDER BY sort")]
    def rec(kind, back, odo=None, amount=0, qty=None, price=None, cat="", place="", memo=""): return c.execute("INSERT INTO rec(car_id,kind,date,odo,amount,qty,price,is_full,missed,category,place,memo) VALUES(?,?,?,?,?,?,?,1,0,?,?,?)", (car, kind, t - back, odo, amount, qty, price, cat, place, memo)).lastrowid
    odo = 30000; ids = []
    for i in range(24): odo += r.randint(380, 520); ids.append(rec("FUEL", 340 - i * 14, odo, r.randint(15, 30) * 1000, r.randint(30000, 60000), 347.2, place=("하늘 충전소", "새길 충전소", "알뜰 충전소", "바다 충전소")[i % 4], memo="메모 '따옴표' \"둘\" 😀" if i == 3 else ""))
    for i in range(3): k = rec("CARE", 300 - i * 90, 31000 + i * 2500, 45000, place="새길 카센터"); ids.append(k); [c.execute("INSERT INTO rec_item VALUES(?,?)", (k, x)) for x in items[i:i + 2]]
    rec("COST", 200, None, 612000, cat="보험"); rec("COST", 30, None, 38400, cat="통행료"); rec("ODO", 5, odo + 60)
    d = os.path.dirname(f); sh(f"mkdir -p {DATA}/files/photos {DATA}/files/tracks")
    for i in range(5):
        n = f"{'%08x' % r.getrandbits(32)}-0000-4000-8000-{'%012x' % i}.jpg"; Image.effect_noise((900, 600), 60).convert("RGB").save(f"{d}/{n}", quality=80); adb("push", f"{d}/{n}", f"{DATA}/files/photos/{n}"); c.execute("INSERT INTO photo VALUES(?,?,?)", (ids[i // 2], n, i % 2))
    if not c.execute("SELECT 1 FROM sqlite_master WHERE name='trip'").fetchone(): i = None
    for i in range(12 if i is not None else 0):
        m = (t - 20 + i) * 1440 + 480; c.execute("INSERT INTO trip(car_id,start,minutes,km,fuel,idle,temp) VALUES(?,?,?,?,?,?,?)", (car, m, 22, 11.5 + i, .8, 3, 4.5)); open(f"{d}/t", "wb").write(track(240, r)); adb("push", f"{d}/t", f"{DATA}/files/tracks/{car}-{m}.trk")
    c.commit(); c.execute("PRAGMA wal_checkpoint(TRUNCATE)"); c.close(); put(f)


def put(f):
    """있던 파일에 덮어 적어 주인과 꼬리표(SELinux)를 그대로 둔다. 새로 넣은 사진과 경로에는 앱 것과 같은 꼬리표를 붙인다."""
    who = sh(f"stat -c %u {DATA}").strip(); tag = sh(f"stat -c %C {DATA}/files").strip(); adb("push", f, "/data/local/tmp/seed.db")
    sh(f"cat /data/local/tmp/seed.db > {DATA}/databases/chagok.db; rm -f /data/local/tmp/seed.db {DATA}/databases/chagok.db-*; chown -R {who}:{who} {DATA}/files; chcon -R {tag} {DATA}/files")


def wipe():
    """기록과 사진과 경로를 비운다. 차만 남긴다."""
    stop(); f = pull(); c = sqlite3.connect(f); c.execute("PRAGMA wal_checkpoint(TRUNCATE)"); [c.execute(f"DELETE FROM {t}") for t in ("photo", "rec_item", "rec") + (("trip",) if c.execute("SELECT 1 FROM sqlite_master WHERE name='trip'").fetchone() else ())]; c.commit(); c.execute("PRAGMA wal_checkpoint(TRUNCATE)"); c.close(); put(f); sh(f"rm -f {DATA}/files/photos/* {DATA}/files/tracks/*")
