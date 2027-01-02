#!/usr/bin/env python3
"""시험에 쓸 설치 파일을 만든다. 나간 설치 파일은 공개 주소에서 받아 지문을 견준다.
시험용은 나간 것에 parts/ 의 자원을 덮고, 이 자리에서 만든 버리는 열쇠로 서명한다. 진짜 열쇠는 여기에 없고, 필요하지도 않다."""
import hashlib, io, json, os, subprocess, sys, time, urllib.error, urllib.request, zipfile

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
AT = "https://pub-5b9f021da9864458a3955bd23a9d52f2.r2.dev/"
KNOWN = {
    "real16.apk": ("chagok-1.6-5dd5f862.apk", "5dd5f8624ebb4743e86dd70b28c5c36af4086a30516ae080175967940e73ccbd"),
    "real17.apk": ("chagok-1.7-9ce65880.apk", "9ce65880577acb73330e87fd0ada30b5ba74c2e3e14e4e8bd950c2badc08094f"),
    "real18.apk": ("chagok-1.8-8ca2ce01.apk", "8ca2ce010d9dd4dd11bcfacf7550d53c7d0f9e0c5bedd62c973addef89c185d0"),
    "real19.apk": ("chagok-1.9-01b11419.apk", "01b11419e8a1904f8e85a602f8719415a5e9cd0430f6c9ed6187f97758297318"),
    "real110.apk": ("chagok-1.10-aaa2da73.apk", "aaa2da730b19b234c66c2af23c270a24a9decca39fb11571f1f1d3301413db6e"),
}
# 가상 폰은 x86_64 다. 나간 앱에는 폰이 쓰는 arm64 만 들어 있어, 시험용에만 같은 판의 라이브러리를 더한다.
ORT = "https://repo1.maven.org/maven2/com/microsoft/onnxruntime/onnxruntime-android/1.24.3/onnxruntime-android-1.24.3.aar"
ORT_AAR = "67397e4a970e75617f765d2015ceaf911917e1d822276cfb5792744e8085cbce"
ORT_SHA = {"libonnxruntime.so": "2328d9481be5869dd8c4be96eb57b38a0105db17f1fe696a903c02a0988f0bd9", "libonnxruntime4j_jni.so": "c840cb9d07909d1f8cb72ff54307dcb30fb3699bc1a9836f45866a6f6368a6a6"}


def tools():
    d = os.environ["ANDROID_HOME"] + "/build-tools/"
    return d + max((v for v in os.listdir(d) if v.replace(".", "").isdigit()), key=lambda v: [int(x) for x in v.split(".")]) + "/"
def get(url):
    """받는다. 서버가 쉬라고 하면 그만큼 쉬었다 몇 번만 더 해 본다."""
    for k in range(5):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "chagok-test"}), timeout=120) as r: return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == 4: raise
            n = e.headers.get("Retry-After", ""); n = int(n) if n.isdigit() else 30 * (k + 1); print("쉬었다 다시", n, "초", flush=True); time.sleep(min(n, 180))
def sha(b): return hashlib.sha256(b).hexdigest()
def keep(url, want):
    """지문이 정해진 파일은 got/ 에 두고 다시 받지 않는다."""
    os.makedirs("got", exist_ok=True); f = "got/" + want
    if not os.path.exists(f): b = get(url); open(f, "wb").write(b)
    b = open(f, "rb").read(); assert sha(b) == want, url; return b
def run(*a): subprocess.run(a, check=True)


def pack(base, over, libs, out):
    """[base] 에 [over] 를 덮고 라이브러리를 더한다. 압축하지 않은 것은 그대로 둔다. 서명은 뺀다."""
    more = {}
    if over:
        o = zipfile.ZipFile(over); more = {n: o.read(n) for n in o.namelist()} | libs
    with zipfile.ZipFile(base) as z, zipfile.ZipFile(out, "w") as w:
        for i in z.infolist():
            if i.filename.startswith("META-INF/") and i.filename.endswith((".SF", ".RSA", ".MF")): continue
            w.writestr(zipfile.ZipInfo(i.filename), more.pop(i.filename) if i.filename in more else z.read(i), i.compress_type)
        for n, b in more.items(): w.writestr(zipfile.ZipInfo(n), b, zipfile.ZIP_DEFLATED)


def sign(src, out, key):
    t = tools(); run(t + "zipalign", "-f", "4", src, "al.apk"); run(t + "apksigner", "sign", "--ks", key + ".jks", "--ks-pass", "pass:only-for-test", "--out", out, "al.apk")


def delta(base, f, want, out):
    """아직 내보내지 않은 설치 파일을 나간 것과 다른 곳만으로 똑같이 되살린다."""
    z = zipfile.ZipFile(f); b = open(base, "rb").read(); lit = io.BytesIO(z.read("lit")); got = b"".join(lit.read(n) + b[at:at + l] for n, at, l in json.loads(z.read("ops.json"))); assert sha(got) == want, out; open(out, "wb").write(got)


def main(kind):
    raw = get(AT + "latest.json"); open("latest.json", "wb").write(raw); now = json.loads(raw); print("공개 주소의 지금 버전", now["name"], now["code"], flush=True)
    for f, (n, s) in KNOWN.items():
        open(f, "wb").write(keep(AT + n, s))
    delta("real110.apk", ROOT + "/apps/1.11.delta.zip", "c577b276b5b1bcc9da994f1741cc84de173093ce1c31e4420d44deef503aa546", "real111.apk")
    if kind == "real": return
    aar = zipfile.ZipFile(io.BytesIO(keep(ORT, ORT_AAR))); libs = {}
    for n, s in ORT_SHA.items():
        b = aar.read("jni/x86_64/" + n); assert sha(b) == s, n; libs["lib/x86_64/" + n] = b
    for k in ("test", "other"): run("keytool", "-genkeypair", "-keystore", k + ".jks", "-storepass", "only-for-test", "-alias", "x", "-keyalg", "RSA", "-dname", "CN=" + k, "-validity", "30")
    for base, over, out in ((ROOT + "/apps/1.0.apk", "", "old"), (ROOT + "/apps/1.1.apk", "", "mid"), ("real16.apk", "1.6", "prev"), ("real110.apk", "now", "new"), ("real110.apk", "98", "98"), ("real110.apk", "99", "99")):
        pack(base, over and f"{ROOT}/parts/{over}.zip", libs, "un.apk"); sign("un.apk", out + ".apk", "test")
        if out == "99": sign("un.apk", "fake.apk", "other")


if __name__ == "__main__": main(sys.argv[1])
