# Pocket MCR PC: Sunrise v0.9.1 tabanlı motoru (bizim derlememiz) Windows'ta çalıştıran küçük arayüz.
# Arayüz tasarımı kardeş uygulama "PocketMC PC" ile aynıdır (Android benzeri sol ray + kartlar).
# Sunrise: https://github.com/sunrise-org/sunrise (PolyForm Shield 1.0.0 + Sunrise Additional Terms 1.0). Resmi bir Sunrise/Minecraft ürünü değildir.
# Motor bu exe'nin içinde DEĞİL: kullanıcı onayladıktan sonra github.com/maynamepadric/local-rust-server sürümünden indirilir.
import os, sys, re, json, math, queue, socket, subprocess, threading, time, hashlib, shutil, zipfile, urllib.request, urllib.parse, uuid
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog, filedialog
import tkinter.font as tkfont
import pcfix

VERSION = "1.4.2"
ENG_TAG = "pocket-mcr-win-0.1.4.1"
ENG_URL = "https://github.com/maynamepadric/local-rust-server/releases/download/pocket-mcr-engine-win-0.1.4.1/pocket-mcr-win-0.1.4.1.zip"
ENG_SHA256 = "01392cc0973eb14b2005a98fe35ecd6e09538f34da1e5212dc7a61b07402987a"
JAR_URL = "https://piston-data.mojang.com/v1/objects/33680f5f2ac32864d6d7cf5e56a705fdb3e05f4c/server.jar"
JAR_SHA1 = "33680f5f2ac32864d6d7cf5e56a705fdb3e05f4c"
JRE_URL = "https://api.adoptium.net/v3/binary/latest/25/ga/windows/x64/jdk/hotspot/normal/eclipse"
RES_MARK = "block-behaviours.json"

APP = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "PocketMCR")
ENG = os.path.join(APP, "engine")
JRE = os.path.join(APP, "jdk25")
RES = os.path.join(APP, "res")
SRV = os.path.join(APP, "server")
TMP = os.path.join(APP, "tmp")
JARF = os.path.join(APP, "server.jar")
CFGF = os.path.join(APP, "config.json")
PIDF = os.path.join(APP, "server.pid")
CF = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
BAK = os.path.join(APP, "backups")
UA = {"User-Agent": "PocketMCR-PC/" + VERSION}
BG, PANEL, LINE, FG, MUTED, RED, AMBER, DARK = "#0b1210", "#131f1b", "#2b3a34", "#e8f0ec", "#8fa098", "#ff8a83", "#e0b341", "#080e0c"
ACCENTS = {"Yeşil": ("#72DF91", "#0D2B1A", "#1F3B2C"), "Kırmızı": ("#FF8A83", "#3A0D0B", "#472320"), "Mavi": ("#88BAFF", "#0A2342", "#1F3452")}
RAINBOW = ["#FF5252", "#FF9800", "#FFEB3B", "#66BB6A", "#29B6F6", "#7E57C2", "#EC407A", "#FF5252"]
F = "Segoe UI"

TERMS = (
    "POCKET MCR PC - KULLANICI SÖZLEŞMESİ VE BİLGİLENDİRME\n\n"
    "1. Bu uygulama, bilgisayarınızda kendi Minecraft: Java Edition sunucunuzu çalıştırmanıza yarayan ücretsiz bir araçtır. "
    "Resmî bir Minecraft ürünü değildir; Mojang, Microsoft veya Sunrise ile bağlantılı ya da onlar tarafından onaylanmış değildir.\n\n"
    "2. Motor Sunrise'a dayanır (https://github.com/sunrise-org/sunrise; PolyForm Shield 1.0.0 + Sunrise Additional Terms 1.0). "
    "Pocket MCR, Sunrise v0.9.1 kaynağından derlenmiş bir sürüm kullanır; derlemenin kaynağı herkese açıktır "
    "(github.com/maynamepadric/local-rust-server, dal pocket-mcr-pc). Bu uygulama bir Sunrise ürünü değildir.\n\n"
    "3. İNDİRİLECEKLER (kurulum internetten yaklaşık 350-450 MB indirir, en az 1,5 GB boş alan gerekir):\n"
    "   - Motor ve hazırlama aracı: github.com/maynamepadric/local-rust-server\n"
    "   - Java 25 geliştirme kiti (Eclipse Temurin JDK, ~200 MB): adoptium.net\n"
    "   - Oyun sunucu dosyası (server.jar): Mojang'ın sunucusu; bilgisayarınızda hazırlanır, kimseye dağıtılmaz.\n"
    "   Hepsi siz onayladıktan sonra, yönetici izni gerekmeden %LOCALAPPDATA%\\PocketMCR klasörüne iner.\n\n"
    "4. Minecraft: Java Edition'ın resmî ve yasal bir kopyasına sahip olduğunuzu ve Mojang EULA'sına (https://aka.ms/MinecraftEULA) uyacağınızı kabul edersiniz.\n\n"
    "5. Sunucu varsayılan olarak çevrimdışı modda (online-mode kapalı) çalışır; bu yüzden izin listesi (whitelist) açık gelir ve açık tutmanız önerilir. "
    "Sunucunuza girenlerden ve paylaştığınız adresten siz sorumlusunuz.\n\n"
    "6. Uygulama \"olduğu gibi\" sunulur, garanti yoktur; beta aşamasında veri kaybı olabilir. Motor hâlâ gelişmektedir; dünyalarınızı yedekleyin.\n\n"
    "7. Gizlilik: hesap istenmez, verileriniz bir sunucumuza gönderilmez. İndirme sırasında GitHub, Adoptium ve Mojang IP adresinizi görebilir.\n\n"
    "8. Bu metin bilgilendirme amaçlıdır, hukuki danışmanlık değildir. Kabul etmezseniz uygulamayı kullanmayın."
)


# ---------- yardımcılar ----------
def cfg():
    try:
        with open(CFGF, encoding="utf-8") as f: return json.load(f)
    except Exception: return {}

_cfg_lock = threading.Lock()
def save_cfg(c):
    os.makedirs(APP, exist_ok=True)
    with _cfg_lock:
        tmp = CFGF + ".%d.tmp" % threading.get_ident()
        with open(tmp, "w", encoding="utf-8") as f: json.dump(c, f)
        os.replace(tmp, CFGF)

def cur_port():
    try: return int(cfg().get("port", "25565"))
    except Exception: return 25565

def eng_exe(): return os.path.join(ENG, "sunrise-engine.exe")
def prep_exe(): return os.path.join(ENG, "sunrise-prepare.exe")
def java_exe(): return os.path.join(JRE, "bin", "java.exe")

def engine_ok():
    try: tag = open(os.path.join(ENG, ".tag")).read().strip()
    except Exception: tag = ""
    return tag == ENG_TAG and os.path.isfile(eng_exe()) and os.path.isfile(prep_exe())

def prepared(): return os.path.isfile(os.path.join(RES, RES_MARK))
def inited(): return os.path.isfile(os.path.join(SRV, "server.properties"))
def ready(): return engine_ok() and prepared() and inited()

def port_free(p):
    s = socket.socket(); s.settimeout(1)
    try: s.bind(("0.0.0.0", int(p))); return True
    except OSError: return False
    finally: s.close()

def find_free_port(start=25565):
    for p in range(start, 65535):
        if port_free(p): return p
    return start

def kill_pid(pid):
    try: subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True, creationflags=CF, timeout=10)
    except Exception: pass

def kill_orphan():
    try: kill_pid(int(open(PIDF).read().strip())); time.sleep(1.5)
    except Exception: pass
    try: os.remove(PIDF)
    except Exception: pass

def local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(("8.8.8.8", 80)); ip = s.getsockname()[0]; s.close(); return ip
    except Exception:
        return "127.0.0.1"

def single_instance():
    global _LOCK
    _LOCK = socket.socket()
    try: _LOCK.bind(("127.0.0.1", 47654)); return True
    except OSError: return False

def run_cmd(args, on_line, cwd=None, env=None):
    p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", creationflags=CF, cwd=cwd, env=env)
    for l in p.stdout: on_line(l.rstrip())
    return p.wait()

def offline_uuid(name):
    b = bytearray(hashlib.md5(("OfflinePlayer:" + name).encode("utf-8")).digest())
    b[6] = (b[6] & 0x0f) | 0x30; b[8] = (b[8] & 0x3f) | 0x80
    return str(uuid.UUID(bytes=bytes(b)))

def read_props():
    d = {}
    try:
        for l in open(os.path.join(SRV, "server.properties"), encoding="utf-8").read().splitlines():
            if l and not l.startswith("#") and "=" in l:
                k, v = l.split("=", 1); d[k] = v
    except Exception: pass
    return d

def write_props(upd):
    p = os.path.join(SRV, "server.properties")
    try: lines = open(p, encoding="utf-8").read().splitlines()
    except Exception: lines = []
    seen = set()
    for i, l in enumerate(lines):
        k = l.split("=", 1)[0]
        if "=" in l and not l.startswith("#") and k in upd: lines[i] = "%s=%s" % (k, upd[k]); seen.add(k)
    for k, v in upd.items():
        if k not in seen: lines.append("%s=%s" % (k, v))
    os.makedirs(SRV, exist_ok=True)
    with open(p, "w", encoding="utf-8") as f: f.write("\n".join(lines) + "\n")

def jlist(name):
    try:
        with open(os.path.join(SRV, name), encoding="utf-8") as f: return json.load(f)
    except Exception: return []

def jsave(name, data):
    os.makedirs(SRV, exist_ok=True)
    with open(os.path.join(SRV, name), "w", encoding="utf-8") as f: json.dump(data, f, indent=2)

def list_add(file, name, op=False):
    l = [e for e in jlist(file) if e.get("name", "").lower() != name.lower()]
    e = {"uuid": offline_uuid(name), "name": name}
    if op: e.update({"level": 4, "bypassesPlayerLimit": False})
    l.append(e); jsave(file, l)

def list_remove(file, name):
    jsave(file, [e for e in jlist(file) if e.get("name", "").lower() != name.lower()])

def http(url, timeout=30):
    return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=timeout)

def download(url, dest, cb, sha256=None, sha1=None):
    # kaldığı yerden devam eder, bağlantı kopunca yeniden dener, sha doğrular (pcfix.fetch)
    def note(m):
        try: log(m)
        except Exception: pass
    pcfix.fetch(url, dest, cb, sha256=sha256, sha1=sha1, note=note)

def dsize(p):
    if os.path.isfile(p): return os.path.getsize(p)
    t = 0
    for r, _, fs in os.walk(p):
        for f in fs:
            try: t += os.path.getsize(os.path.join(r, f))
            except OSError: pass
    return t

def mb(b): return "%d MB" % (b // 1048576) if b >= 1048576 else "%d KB" % (b // 1024)

# ---------- dünya yardımcıları (tek dünya: SRV\world) ----------
def world_dir(): return os.path.join(SRV, "world")
def world_ok(): return os.path.isfile(os.path.join(world_dir(), "level.dat"))
def stamp(): return time.strftime("%Y%m%d-%H%M%S")
def world_backups():
    try: return sorted(n for n in os.listdir(SRV) if n.startswith("world.bak-") and os.path.isdir(os.path.join(SRV, n)))
    except Exception: return []

def zip_dir(src, dest, prefix, cb=None):
    files = []
    for r, _, fs in os.walk(src):
        for f in fs:
            if f != "session.lock": files.append(os.path.join(r, f))
    tmp = dest + ".part"
    with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
        for i, p in enumerate(files):
            try: z.write(p, os.path.join(prefix, os.path.relpath(p, src)))
            except OSError: pass
            if cb: cb((i + 1) / max(len(files), 1) * 0.9)
    with zipfile.ZipFile(tmp) as z:
        if z.testzip() is not None: raise RuntimeError("Zip doğrulanamadı")
    os.replace(tmp, dest)
    if cb: cb(1.0)

def safe_extract(zf, dest, cb=None):
    root = os.path.realpath(dest); names = zf.namelist()
    for n in names:
        t = os.path.realpath(os.path.join(dest, n))
        if t != root and not t.startswith(root + os.sep): raise RuntimeError("Zip güvenli değil: " + n)
    for i, n in enumerate(names):
        zf.extract(n, dest)
        if cb: cb((i + 1) / max(len(names), 1))

def import_world_zip(path, cb):
    if not zipfile.is_zipfile(path): raise RuntimeError("Bu bir zip dosyası değil.")
    tmp = os.path.join(TMP, "import"); shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    try:
        with zipfile.ZipFile(path) as z: safe_extract(z, tmp, lambda f: cb(f * 0.8))
        found = None
        for r, ds, fs in os.walk(tmp):
            if "level.dat" in fs: found = r; break
        if not found: raise RuntimeError("Zip içinde level.dat yok, bu bir Minecraft dünyası değil.")
        w = world_dir(); bak = None
        os.makedirs(SRV, exist_ok=True)
        if os.path.exists(w): bak = w + ".bak-" + stamp(); os.rename(w, bak)
        try: shutil.move(found, w)
        except Exception:
            if bak and not os.path.exists(w): os.rename(bak, w)
            raise
        cb(1.0)
    finally: shutil.rmtree(tmp, ignore_errors=True)

def new_world_backup(cb):
    """Eski dünyayı zip olarak APP\\backups içine alır, sonra siler. Yedek yolunu döndürür."""
    os.makedirs(BAK, exist_ok=True); out = os.path.join(BAK, "world-%s.zip" % stamp())
    if world_ok(): zip_dir(world_dir(), out, "world", cb)
    else: out = ""
    shutil.rmtree(world_dir(), ignore_errors=True)
    return out

def open_dir(d):
    os.makedirs(d, exist_ok=True)
    try: os.startfile(d)
    except Exception: pass


# ---------------- internet tüneli (Pinggy, Windows'un kendi ssh.exe'si ile) ----------------
ANSI = re.compile(r"\x1b(\[[0-9;?]*[ -/]*[@-~]|\][^\x07]*\x07|[()][0-9A-Za-z])")

def tunnel_parse(t):
    m = re.search(r"tcp://([^\s:/]+):(\d+)", t)
    if m: return "%s:%s" % (m.group(1), m.group(2))
    for m in re.finditer(r"([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+):(\d{3,5})", t):
        h, p = m.group(1), m.group(2)
        if h.endswith("a.pinggy.io") or p in ("443", "22"): continue
        if "pinggy" in h or h.endswith(".link"): return "%s:%s" % (h, p)
    return None

class Tunnel:
    def __init__(self, emit):
        self.emit = emit; self.gen = 0; self.proc = None; self.on = False

    def key(self):
        k = os.path.join(APP, "tunnel_key")
        if not os.path.exists(k):
            kg = shutil.which("ssh-keygen")
            if not kg: raise RuntimeError("OpenSSH İstemcisi kurulu değil (Ayarlar > Uygulamalar > İsteğe bağlı özellikler)")
            os.makedirs(APP, exist_ok=True)
            subprocess.run([kg, "-t", "ed25519", "-N", "", "-f", k, "-q"], check=True, creationflags=CF)
        return k

    def start(self, port):
        if self.on: return
        if not shutil.which("ssh"): raise RuntimeError("Tünel için OpenSSH İstemcisi gerekir: Ayarlar > Uygulamalar > İsteğe bağlı özellikler > OpenSSH İstemcisi")
        self.key(); self.on = True; self.gen += 1; g = self.gen
        threading.Thread(target=self._loop, args=(g, port), daemon=True).start()

    def stop(self):
        self.gen += 1; self.on = False
        try:
            if self.proc: self.proc.kill()
        except Exception: pass
        self.emit("Kapalı", None, 0)

    def _loop(self, g, port):
        wait = 5
        while self.gen == g:
            got = self._once(g, port)
            if self.gen != g: break
            self.emit("Yeniden bağlanıyor...", None, 0)
            wait = 5 if got else min(wait * 2, 60)
            for _ in range(wait):
                if self.gen != g: return
                time.sleep(1)

    def _once(self, g, port):
        got = False
        try:
            self.emit("Bağlanıyor...", None, 0)
            cmd = ["ssh", "-tt", "-p", "443", "-i", self.key(), "-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=no",
                   "-o", "UserKnownHostsFile=" + os.devnull, "-o", "ServerAliveInterval=30", "-o", "ExitOnForwardFailure=yes",
                   "-R", "0:127.0.0.1:%d" % port, "tcp@a.pinggy.io"]
            p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, creationflags=CF)
            self.proc = p; acc = ""
            self.emit("Bağlı, kod bekleniyor...", None, 0)
            while self.gen == g:
                b = p.stdout.read1(4096) if hasattr(p.stdout, "read1") else p.stdout.read(1)
                if not b: break
                acc = (acc + ANSI.sub("", b.decode("utf-8", "replace")))[-6000:]
                if not got:
                    a = tunnel_parse(acc)
                    if a: got = True; self.emit("Bağlı", a, time.time() + 3600)
            try: p.kill()
            except Exception: pass
        except Exception as e:
            if self.gen == g: self.emit("Hata: %s" % e, None, 0)
        return got


# ---------------- For Players (ntfy tabanlı, Android ile aynı protokol) ----------------
def new_code():
    import secrets
    a = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"; s = "".join(secrets.choice(a) for _ in range(12))
    return "-".join(s[i:i + 4] for i in (0, 4, 8))

def _clean(s): return "".join(ch for ch in s if ord(ch) >= 32 and ord(ch) != 127)[:120]

class Relay:
    DEFAULT = "https://ntfy.sh"
    def __init__(self, emit):
        self.emit = emit; self.gen = 0; self.last_sig = ""; self.last_post = 0.0; self.th = None
    def enabled(self): return bool(cfg().get("relay_on"))
    def base(self): return (cfg().get("relay") or self.DEFAULT).strip().rstrip("/")
    def code(self):
        c = cfg()
        if not c.get("pair"): c["pair"] = new_code(); save_cfg(c)
        return c["pair"]
    def regen(self):
        c = cfg(); c["pair"] = new_code(); c.pop("relay_since", None); save_cfg(c); self.last_sig = ""
    def pair_string(self): return self.code() if self.base() == self.DEFAULT else "PMC1|%s|%s" % (self.code(), self.base())
    def link(self): return "pmc://join?c=" + self.code() + ("" if self.base() == self.DEFAULT else "&r=" + urllib.parse.quote(self.base(), safe=""))
    def topic(self, suf): return "pmc-%s-%s" % (self.code(), suf)
    def post(self, suf, obj):
        try:
            req = urllib.request.Request("%s/%s" % (self.base(), self.topic(suf)), data=json.dumps(obj).encode("utf-8"), headers=UA, method="POST")
            with urllib.request.urlopen(req, timeout=15) as r: return 200 <= r.status < 300
        except Exception: return False
    def announce(self, text, say=None):
        if self.enabled(): self.post("s", {"t": "msg", "text": text, "ts": int(time.time() * 1000)})
        if say: say("say " + re.sub(r"[\r\n]", " ", text))
    def chat(self, name, text, say=None, ingame=False):
        if self.enabled(): self.post("s", {"t": "chat", "name": name, "text": text, "ts": int(time.time() * 1000)})
        if ingame and say: say("say [%s] %s" % (name, text))
    def publish(self, st, pct, on, mx, mc, addr, exp_ms, force=False):
        """st: 'Çalışıyor' / 'Başlıyor…' / 'Kapalı' (oyuncu uygulaması bu metinleri bekler)"""
        if not self.enabled(): return
        sig = "%s|%s|%s|%s|%s" % (st, pct, addr, exp_ms, on); now = time.time()
        if not force and sig == self.last_sig and now - self.last_post < 20 * 60: return
        j = {"t": "status", "st": st, "sleep": False, "pct": pct, "on": on, "max": mx, "mc": mc, "boot": int(cfg().get("boot_s", 90)), "ts": int(now * 1000)}
        if addr: j.update({"addr": addr, "exp": exp_ms, "sid": exp_ms})
        if self.post("s", j): self.last_sig = sig; self.last_post = now
    def handle(self, msg):
        try: j = json.loads(msg)
        except Exception: return
        name = j.get("name", "")
        if not re.fullmatch(r"[A-Za-z0-9_]{3,16}", name or ""): return
        t = j.get("t")
        if t == "wl": self.emit("wl", name, "")
        elif t == "chat":
            tx = _clean(j.get("text", ""))
            if tx.strip(): self.emit("chat", name, tx)
    def start(self):
        if self.th and self.th.is_alive(): return
        self.gen += 1; g = self.gen
        self.th = threading.Thread(target=self._listen, args=(g,), daemon=True); self.th.start()
    def stop(self): self.gen += 1
    def _listen(self, g):
        while self.gen == g:
            if not self.enabled(): time.sleep(10); continue
            since = cfg().get("relay_since") or str(int(time.time()))
            try:
                req = urllib.request.Request("%s/%s/json?since=%s" % (self.base(), self.topic("p"), since), headers=UA)
                with urllib.request.urlopen(req, timeout=120) as r:
                    for raw in r:
                        if self.gen != g or not self.enabled(): break
                        try: o = json.loads(raw)
                        except Exception: continue
                        if o.get("event") != "message": continue
                        since = o.get("id", since); c = cfg(); c["relay_since"] = since; save_cfg(c)
                        self.handle(o.get("message", ""))
            except Exception: pass
            for _ in range(8):
                if self.gen != g: return
                time.sleep(1)

# ---------------- Windows bildirimi (ek paket gerekmez: PowerShell + Windows API) ----------------
def toast(title, text):
    if os.name != "nt": return False
    import base64, html
    xml = '<toast><visual><binding template="ToastGeneric"><text>%s</text><text>%s</text></binding></visual></toast>' % (html.escape(title), html.escape(text))
    ps = ("$ErrorActionPreference='Stop';"
          "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null;"
          "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null;"
          "$x = New-Object Windows.Data.Xml.Dom.XmlDocument; $x.LoadXml('%s');"
          "$id = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe';"
          "[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($id).Show([Windows.UI.Notifications.ToastNotification]::new($x))") % xml.replace("'", "''")
    try:
        subprocess.Popen(["powershell", "-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-EncodedCommand",
                          base64.b64encode(ps.encode("utf-16-le")).decode()], creationflags=CF, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True
    except Exception: return False


# ---------------- sunucu süreci (Rust motoru) ----------------
class Server:
    def __init__(self, on_line, on_state):
        self.p = None; self.on_line = on_line; self.on_state = on_state; self.t0 = 0

    @property
    def running(self): return self.p is not None and self.p.poll() is None

    def start(self, port):
        if self.running: return
        self.p = subprocess.Popen([eng_exe(), "--resources", RES, "--dedicated", "--nogui", "--port", str(port)], cwd=SRV, stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", creationflags=CF, bufsize=1)
        try: open(PIDF, "w").write(str(self.p.pid))
        except Exception: pass
        self.t0 = time.time(); self.on_state(True)
        threading.Thread(target=self._read, args=(self.p,), daemon=True).start()

    def _read(self, p):
        for l in p.stdout: self.on_line(l.rstrip("\n"))
        p.wait()
        try: os.remove(PIDF)
        except Exception: pass
        self.on_line("[Pocket MCR] Sunucu durdu (kod %s)" % p.returncode); self.on_state(False)

    def send(self, cmd):
        if self.running:
            try: self.p.stdin.write(cmd + "\n"); self.p.stdin.flush()
            except Exception: pass

    def stop(self):
        self.send("stop")
        def w(p=self.p):
            for _ in range(40):
                if p.poll() is not None: return
                time.sleep(0.5)
            if p.poll() is None: kill_pid(p.pid)
        threading.Thread(target=w, daemon=True).start()

    def rss_mb(self):
        try:
            out = subprocess.run(["tasklist", "/FI", "PID eq %d" % self.p.pid, "/FO", "CSV", "/NH"], capture_output=True, text=True, creationflags=CF, timeout=5).stdout
            return int(re.sub(r"\D", "", out.strip().split('","')[-1])) // 1024
        except Exception: return 0


def terms_gate(root):
    if cfg().get("terms") == 2 or os.path.isfile(os.path.join(APP, "terms2.ok")): return True
    w = tk.Toplevel(root); w.title("Kullanıcı sözleşmesi"); w.geometry("680x560"); w.configure(bg=BG)
    try: w.update_idletasks(); w.grab_set()
    except Exception: pass
    tk.Label(w, text="Kullanıcı sözleşmesi", bg=BG, fg=FG, font=(F, 15, "bold")).pack(anchor="w", padx=14, pady=(14, 6))
    t = tk.Text(w, wrap="word", bg=DARK, fg=FG, borderwidth=0, padx=12, pady=10, font=(F, 10)); t.pack(fill="both", expand=True, padx=14, pady=4)
    t.insert("1.0", TERMS); t.configure(state="disabled")
    ok = tk.BooleanVar(); res = {"v": False}
    tk.Label(w, text="Kabul düğmesi, metni sonuna kadar kaydırınca açılır.", bg=BG, fg=MUTED, font=(F, 9)).pack(anchor="w", padx=14)
    cb = tk.Checkbutton(w, text="Okudum, anladım ve kabul ediyorum", variable=ok, state="disabled", bg=BG, fg=FG, selectcolor=PANEL, activebackground=BG, activeforeground=FG, disabledforeground=MUTED)
    cb.pack(anchor="w", padx=14, pady=4)
    b = tk.Button(w, text="Kabul et ve devam et", state="disabled", bg=ACCENTS["Yeşil"][0], fg=ACCENTS["Yeşil"][1], font=(F, 10, "bold"), relief="flat", padx=18, pady=8); b.pack(pady=10)
    def chk(*_):
        try:
            end = t.yview()[1] >= 0.99
            if end: cb.configure(state="normal")
            b.configure(state="normal" if ok.get() and end else "disabled")
            w.after(300, chk)
        except tk.TclError: pass
    def go():
        c = cfg(); c["terms"] = 2; save_cfg(c); res["v"] = True; w.destroy()
    b.configure(command=go); chk()
    root.wait_window(w)
    return res["v"]


# ---------------- arayüz (PocketMC PC ile aynı düzen) ----------------
def build_ui(root):
    c0 = cfg(); aname = c0.get("accent", "Yeşil")
    if aname not in ACCENTS: aname = "Yeşil"
    T = dict(zip(("acc", "on", "deep"), ACCENTS[aname]))
    reg = []
    root.title("Pocket MC R " + VERSION); root.geometry("1100x680"); root.minsize(900, 560); root.configure(bg=BG)
    for fn in ("TkDefaultFont", "TkTextFont", "TkMenuFont"):
        try: tkfont.nametofont(fn).configure(family=F, size=10)
        except Exception: pass

    def R(w, **kw):
        reg.append((w, kw)); w.configure(**{o: T[t] for o, t in kw.items()}); return w

    st = ttk.Style(); st.theme_use("clam")
    def styles():
        st.configure(".", background=BG, foreground=FG, fieldbackground=PANEL, bordercolor=LINE, lightcolor=PANEL, darkcolor=PANEL, troughcolor=PANEL)
        st.configure("TFrame", background=BG); st.configure("TLabel", background=BG, foreground=FG)
        st.configure("TButton", background=PANEL, foreground=FG, padding=(12, 7), borderwidth=1, relief="flat")
        st.map("TButton", background=[("active", T["deep"]), ("disabled", BG)], foreground=[("disabled", MUTED)])
        st.configure("Acc.TButton", background=T["acc"], foreground=T["on"], font=(F, 10, "bold"))
        st.map("Acc.TButton", background=[("active", T["acc"]), ("disabled", PANEL)], foreground=[("disabled", MUTED)])
        st.configure("Red.TButton", background=RED, foreground="#3A0D0B", font=(F, 10, "bold"))
        st.map("Red.TButton", background=[("active", RED), ("disabled", PANEL)], foreground=[("disabled", MUTED)])
        st.configure("Del.TButton", background=PANEL, foreground=RED)
        st.configure("TCheckbutton", background=PANEL, foreground=FG); st.map("TCheckbutton", background=[("active", PANEL)])
        st.configure("Bg.TCheckbutton", background=BG, foreground=FG); st.map("Bg.TCheckbutton", background=[("active", BG)])
        st.configure("TEntry", fieldbackground=DARK, foreground=FG, insertcolor=FG, bordercolor=LINE)
        st.configure("Vertical.TScrollbar", background=PANEL, troughcolor=BG, arrowcolor=MUTED)
    styles()

    def retheme():
        styles()
        for w, kw in reg:
            try: w.configure(**{o: T[t] for o, t in kw.items()})
            except Exception: pass
        cons.tag_configure("a", foreground=T["acc"])

    # ---- küçük yardımcılar ----
    def L(parent, text="", size=10, bold=False, color=FG, **kw):
        bg = kw.pop("bg", None) or parent.cget("bg")
        return tk.Label(parent, text=text, bg=bg, fg=color, font=(F, size, "bold" if bold else "normal"), anchor=kw.pop("anchor", "w"), **kw)

    def card(parent, **kw):
        return tk.Frame(parent, bg=PANEL, highlightbackground=LINE, highlightthickness=1, **kw)

    def eyebrow(parent, text):
        return R(L(parent, text, 8, True, T["acc"]), fg="acc")

    scrollers = set()
    def scroll_frame(parent):
        cv = tk.Canvas(parent, bg=BG, highlightthickness=0); sb = ttk.Scrollbar(parent, orient="vertical", command=cv.yview)
        inner = tk.Frame(cv, bg=BG); win = cv.create_window((0, 0), window=inner, anchor="nw")
        inner.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.bind("<Configure>", lambda e: cv.itemconfigure(win, width=e.width))
        cv.configure(yscrollcommand=sb.set); sb.pack(side="right", fill="y"); cv.pack(side="left", fill="both", expand=True)
        scrollers.add(cv); return inner

    def on_wheel(e):
        """Fare tekerleği: imlecin altındaki en yakın kaydırılabilir sayfayı kaydırır (Text/Listbox/Treeview kendi kendine kaydırır)."""
        try: w = root.winfo_containing(e.x_root, e.y_root)
        except Exception: return
        while w is not None:
            if isinstance(w, (tk.Text, tk.Listbox, ttk.Treeview)): return
            if w in scrollers:
                if w.yview() != (0.0, 1.0): w.yview_scroll(-1 if getattr(e, "num", 0) == 4 else 1, "units")
                return
            w = getattr(w, "master", None)
    def on_wheel_win(e):
        try: w = root.winfo_containing(e.x_root, e.y_root)
        except Exception: return
        while w is not None:
            if isinstance(w, (tk.Text, tk.Listbox, ttk.Treeview)): return
            if w in scrollers:
                if w.yview() != (0.0, 1.0): w.yview_scroll(int(-e.delta / 120) or (-1 if e.delta > 0 else 1), "units")
                return
            w = getattr(w, "master", None)
    root.bind_all("<MouseWheel>", on_wheel_win)
    root.bind_all("<Button-4>", on_wheel); root.bind_all("<Button-5>", on_wheel)

    status_var = tk.StringVar(value="")
    def notify(s): status_var.set(s)
    def clip(s): root.clipboard_clear(); root.clipboard_append(s); notify("Kopyalandı")

    q = queue.Queue()
    def log(s): q.put(("log", s))
    def prog(x): q.put(("prog", x))
    def setp(text, frac=None): q.put(("setp", text, frac))
    S = dict(prog=0.0, stage="", players=set(), maxp=0, rss=0, ready=False, reqs=[], chat=[])
    srv = Server(lambda l: q.put(("line", l)), lambda r: q.put(("state", r)))
    TUN = {"state": "Kapalı", "addr": None, "exp": 0}
    tun = Tunnel(lambda s, a, e: q.put(("tun", s, a, e)))
    relay = Relay(lambda k, a, b: q.put(("relay", k, a, b)))
    busy = {"v": False}

    def push(title, text):
        """Durum çubuğuna yazar; pencere arka plandaysa Windows bildirimi de gönderir."""
        notify("%s: %s" % (title, text))
        try:
            if cfg().get("notify", True) and root.focus_displayof() is None: toast(title, text)
        except Exception: pass

    def run_bg(fn, ok_msg="", after=None, label=""):
        if busy["v"]: return
        busy["v"] = True; S["prog"] = 0.0; S["stage"] = label; refresh_all()
        def w():
            try: fn(); q.put(("done", ok_msg, after))
            except Exception as e: q.put(("err", str(e), None))
        threading.Thread(target=w, daemon=True).start()

    # ---- yerleşim: sol ray + sağ alan ----
    root.columnconfigure(1, weight=1); root.rowconfigure(0, weight=1)
    rail = tk.Frame(root, bg=DARK, width=170); rail.grid(row=0, column=0, sticky="ns"); rail.grid_propagate(False)
    main = tk.Frame(root, bg=BG); main.grid(row=0, column=1, sticky="nsew")
    main.rowconfigure(3, weight=1); main.columnconfigure(0, weight=1)

    brand = tk.Frame(rail, bg=DARK); brand.pack(fill="x", padx=14, pady=(16, 14))
    logo = tk.Label(brand, text="  ", bg=T["acc"]); R(logo, bg="acc"); logo.pack(anchor="w", pady=(0, 6))
    bl = tk.Frame(brand, bg=DARK); bl.pack(anchor="w")
    tk.Label(bl, text="Pocket", bg=DARK, fg=FG, font=(F, 14, "bold")).pack(side="left")
    R(tk.Label(bl, text="MCR", bg=DARK, font=(F, 14, "bold")), fg="acc").pack(side="left")

    NAMES = ["Sunucu", "Konsol", "Oyuncular", "Dünya", "Bağlantı", "Profil"]
    ICONS = ["◉", "›_", "♟", "◈", "⌁", "⚙"]
    navs = []; pages = {}; cur = {"i": 0}; refreshers = {}
    def show(i):
        cur["i"] = i
        for k, p in pages.items(): p.pack_forget()
        pages[i].pack(fill="both", expand=True)
        for k, (b, ic, tx) in enumerate(navs):
            on = k == i
            b.configure(bg=T["deep"] if on else DARK); ic.configure(bg=T["deep"] if on else DARK, fg=T["acc"] if on else MUTED)
            tx.configure(bg=T["deep"] if on else DARK, fg=T["acc"] if on else MUTED, font=(F, 10, "bold" if on else "normal"))
        title.configure(text=NAMES[i])
        if i in refreshers: refreshers[i]()
    for i, (n, ic) in enumerate(zip(NAMES, ICONS)):
        b = tk.Frame(rail, bg=DARK, cursor="hand2"); b.pack(fill="x", padx=8, pady=1)
        a = tk.Label(b, text=ic, bg=DARK, fg=MUTED, width=2, font=(F, 11)); a.pack(side="left", padx=(8, 4), pady=8)
        t = tk.Label(b, text=n, bg=DARK, fg=MUTED, font=(F, 10)); t.pack(side="left")
        for w in (b, a, t): w.bind("<Button-1>", lambda e, i=i: show(i))
        navs.append((b, a, t))
    ipv = tk.StringVar(value=local_ip())
    foot = tk.Frame(rail, bg=DARK); foot.pack(side="bottom", fill="x", padx=14, pady=12)
    tk.Label(foot, text="●", bg=DARK, fg="#4ade80", font=(F, 8)).pack(side="left"); tk.Label(foot, textvariable=ipv, bg=DARK, fg=MUTED, font=(F, 9)).pack(side="left", padx=4)

    # ---- üst çubuk ----
    top = tk.Frame(main, bg="#101b18", height=46); top.grid(row=0, column=0, sticky="ew"); top.pack_propagate(False)
    title = tk.Label(top, text="Sunucu", bg="#101b18", fg=FG, font=(F, 13, "bold")); title.pack(side="left", padx=(16, 0))
    tk.Label(top, text="  / Pocket", bg="#101b18", fg=MUTED, font=(F, 10)).pack(side="left")
    R(tk.Label(top, text="MCR", bg="#101b18", font=(F, 10, "bold")), fg="acc").pack(side="left")
    topbtn = ttk.Button(top, text="▶ Başlat", style="Acc.TButton"); topbtn.pack(side="right", padx=12, pady=6)
    stlbl = tk.Label(top, text="Kapalı", bg="#101b18", fg=MUTED, font=(F, 10)); stlbl.pack(side="right", padx=6)
    dot = tk.Label(top, text="●", bg="#101b18", fg=MUTED, font=(F, 9)); dot.pack(side="right")
    tk.Frame(main, bg=LINE, height=1).grid(row=1, column=0, sticky="ew")

    # ---- ilerleme çubuğu (gökkuşağı; tıklayınca konsol) ----
    barf = tk.Frame(main, bg=BG, cursor="hand2")
    barrow = tk.Frame(barf, bg=BG); barrow.pack(fill="x", padx=16, pady=(8, 2))
    barlbl = tk.Label(barrow, text="", bg=BG, fg=MUTED, font=(F, 10), anchor="w"); barlbl.pack(side="left")
    barpct = tk.Label(barrow, text="0%", bg=BG, fg=FG, font=(F, 10, "bold")); barpct.pack(side="right")
    bar = tk.Canvas(barf, height=14, bg="#222b26", highlightthickness=0); bar.pack(fill="x", padx=16, pady=(0, 8))
    for w in (barf, barrow, barlbl, barpct, bar): w.bind("<Button-1>", lambda e: show(1))
    shift = {"v": 0}
    def hexrgb(h): return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
    def rb_color(x):
        n = len(RAINBOW) - 1; x = x % n; i = int(x); f = x - i
        a = hexrgb(RAINBOW[i]); b = hexrgb(RAINBOW[i + 1]); return "#%02x%02x%02x" % tuple(int(a[k] + (b[k] - a[k]) * f) for k in range(3))
    def starting(): return srv.running and not S["ready"]
    def draw_bar():
        if starting() and not busy["v"]:
            S["prog"] = min(0.92, 0.9 * (1 - math.exp(-(time.time() - srv.t0) / 12.0))); S["stage"] = "Sunucu başlıyor…"
        if barf.winfo_ismapped():
            w = max(bar.winfo_width(), 1); shown = max(0.0, min(1.0, S["prog"])); bar.delete("all")
            fw = int(w * shown); shift["v"] = (shift["v"] + 0.12) % 7
            for x in range(0, fw, 6): bar.create_rectangle(x, 0, min(x + 6, fw), 14, fill=rb_color(shift["v"] + x / 90.0), width=0)
            barpct.configure(text="%d%%" % int(shown * 100)); barlbl.configure(text=S["stage"])
        root.after(80, draw_bar)
    def bar_visible(v):
        if v and not barf.winfo_ismapped(): barf.grid(row=2, column=0, sticky="ew")
        elif not v and barf.winfo_ismapped(): barf.grid_forget()

    body = tk.Frame(main, bg=BG); body.grid(row=3, column=0, sticky="nsew")
    tk.Label(main, textvariable=status_var, bg=BG, fg=MUTED, font=(F, 9), anchor="w").grid(row=4, column=0, sticky="ew", padx=14, pady=(2, 6))
    for i in range(len(NAMES)): pages[i] = tk.Frame(body, bg=BG)

    # =================== 0 SUNUCU ===================
    p0 = scroll_frame(pages[0])
    hero = card(p0); hero.pack(fill="x", padx=14, pady=(14, 8))
    hr = tk.Frame(hero, bg=PANEL); hr.pack(fill="x", padx=16, pady=(14, 0))
    eyebrow(hr, "SUNUCUYA GENEL BAKIŞ").pack(side="left")
    pill = R(tk.Label(hr, text="", bg=T["deep"], fg=T["acc"], font=(F, 8, "bold"), padx=8, pady=2), bg="deep", fg="acc"); pill.pack(side="right")
    hl = tk.Frame(hero, bg=PANEL); hl.pack(fill="x", padx=16, pady=(4, 0))
    tk.Label(hl, text="Dünyan ", bg=PANEL, fg=FG, font=(F, 22, "bold")).pack(side="left")
    herost = R(tk.Label(hl, text="hazır.", bg=PANEL, font=(F, 22, "bold")), fg="acc"); herost.pack(side="left")
    heroaddr = L(hero, "", 10, color=MUTED); heroaddr.pack(fill="x", padx=16, pady=(2, 0))
    herotun = R(L(hero, "", 10, True, T["acc"], cursor="hand2"), fg="acc"); herotun.pack(fill="x", padx=16, pady=(0, 6))
    herotun.bind("<Button-1>", lambda e: TUN["addr"] and clip(TUN["addr"]))
    hb = tk.Frame(hero, bg=PANEL); hb.pack(fill="x", padx=16, pady=(0, 14))
    herobtn = ttk.Button(hb, text="▶ Sunucuyu başlat", style="Acc.TButton"); herobtn.pack(side="left")
    ttk.Button(hb, text="Günlüğü aç", command=lambda: show(1)).pack(side="left", padx=8)
    ttk.Button(hb, text="Adresi kopyala", command=lambda: clip("%s:%d" % (ipv.get(), cur_port()))).pack(side="left")

    tiles = tk.Frame(p0, bg=BG); tiles.pack(fill="x", padx=14)
    for i in range(3): tiles.columnconfigure(i, weight=1, uniform="t")
    def tile(col, label, click=None):
        f = tk.Frame(tiles, bg=PANEL, highlightbackground=LINE, highlightthickness=1, cursor="hand2" if click else ""); f.grid(row=0, column=col, sticky="ew", padx=(0 if col == 0 else 5, 0 if col == 2 else 5))
        L(f, label, 8, color=MUTED).pack(fill="x", padx=10, pady=(8, 0))
        v = R(tk.Label(f, text="—", bg=PANEL, font=(F, 16, "bold"), anchor="w"), fg="acc"); v.pack(fill="x", padx=10, pady=(0, 8))
        if click:
            for w in (f, v): w.bind("<Button-1>", lambda e: click())
        return f, v
    spin = {"n": 0}
    def spin_tile(f):
        spin["n"] = 30
        def step():
            if spin["n"] <= 0: f.configure(highlightbackground=LINE, highlightthickness=1); return
            f.configure(highlightbackground=rb_color(spin["n"] * 0.5), highlightthickness=2); spin["n"] -= 1; root.after(100, step)
        step()
    def refresh_players():
        if srv.running: srv.send("list")
        spin_tile(t_pl)
    t_pl, v_pl = tile(0, "OYUNCU (yenilemek için dokun)", refresh_players)
    t_ram, v_ram = tile(1, "SUNUCU RAM"); t_up, v_up = tile(2, "SÜRE")

    qa = card(p0); qa.pack(fill="x", padx=14, pady=8)
    eyebrow(qa, "HIZLI İŞLEMLER").pack(fill="x", padx=16, pady=(12, 4))
    qr = tk.Frame(qa, bg=PANEL); qr.pack(fill="x", padx=16, pady=(0, 14))
    def need_run():
        if not srv.running: notify("Sunucu kapalı"); return False
        return True
    def save_all():
        if need_run(): srv.send("save-all"); notify("Dünya kaydediliyor…")
    ttk.Button(qr, text="Dünyayı kaydet", command=save_all).pack(side="left")
    say = tk.StringVar(); se_ = ttk.Entry(qr, textvariable=say, width=30); se_.pack(side="left", padx=8)
    def do_say(_=None):
        t = say.get().strip()
        if t and need_run(): srv.send("say " + re.sub(r"[\r\n]", " ", t)); say.set("")
    se_.bind("<Return>", do_say)
    ttk.Button(qr, text="Duyuru gönder", command=do_say).pack(side="left")

    # ---- kurulum (motor + JDK + server.jar + hazırlık + ilk dosyalar) ----
    def setup(wipe=False):
        c = cfg()
        if not c.get("owner"):
            nm = simpledialog.askstring("Oyuncu adı", "Sizin Minecraft oyuncu adınız (sunucu sahibi / operatör):", parent=root)
            nm = (nm or "").strip()
            if not nm: return
            if not re.fullmatch(r"[A-Za-z0-9_]{3,16}", nm): messagebox.showinfo("Pocket MCR", "Oyuncu adı: 3-16 harf, rakam, _"); return
            if not messagebox.askyesno("Mojang EULA", "Mojang'ın EULA'sını (https://aka.ms/MinecraftEULA) okudum ve kabul ediyorum.", parent=root): return
            c["owner"] = nm; save_cfg(c)
        owner = c["owner"]; pt = cur_port()
        def work():
            if wipe:
                setp("Eski dosyalar siliniyor…", 0.0)
                shutil.rmtree(RES, ignore_errors=True); shutil.rmtree(JRE, ignore_errors=True)
            if not engine_ok():
                log("[Kurulum] Motor indiriliyor (yaklaşık 60 MB)…")
                z = os.path.join(APP, "engine.zip")
                download(ENG_URL, z, lambda f: setp("Motor indiriliyor… %d%%" % (f * 100), f * 0.2), sha256=ENG_SHA256)
                setp("Motor açılıyor…", 0.2)
                shutil.rmtree(ENG, ignore_errors=True)
                with zipfile.ZipFile(z) as zf: zf.extractall(ENG)
                open(os.path.join(ENG, ".tag"), "w").write(ENG_TAG)
                os.remove(z)
                shutil.rmtree(RES, ignore_errors=True)  # motor değiştiyse oyun dosyaları yeniden hazırlanır
            [shutil.rmtree(os.path.join(APP, d), ignore_errors=True) for d in ("jre", "jre25")]  # eski Java
            if not os.path.isfile(java_exe()):
                log("[Kurulum] Java 25 (Eclipse Temurin JDK, yaklaşık 200 MB) indiriliyor…")
                z = os.path.join(APP, "jre.zip")
                download(JRE_URL, z, lambda f: setp("Java indiriliyor… %d%%" % (f * 100), 0.2 + f * 0.2))
                setp("Java açılıyor…", 0.4)
                t = os.path.join(APP, "jre.tmp"); shutil.rmtree(t, ignore_errors=True)
                with zipfile.ZipFile(z) as zf: zf.extractall(t)
                top_ = [os.path.join(t, d) for d in os.listdir(t)]
                src = next((p for p in top_ if os.path.isfile(os.path.join(p, "bin", "java.exe"))), None)
                if not src: raise RuntimeError("Java paketi beklenmedik biçimde.")
                shutil.rmtree(JRE, ignore_errors=True); shutil.move(src, JRE); shutil.rmtree(t, ignore_errors=True); os.remove(z)
            if not prepared():
                if not os.path.isfile(JARF):
                    log("[Kurulum] Mojang sunucu dosyası indiriliyor…")
                    download(JAR_URL, JARF, lambda f: setp("server.jar indiriliyor… %d%%" % (f * 100), 0.4 + f * 0.15), sha1=JAR_SHA1)
                log("[Hazırlık] Oyun dosyaları hazırlanıyor (birkaç dakika sürebilir)…")
                setp("Oyun dosyaları hazırlanıyor… (birkaç dakika)", 0.6)
                os.makedirs(TMP, exist_ok=True)
                out = RES + ".tmp"
                env = dict(os.environ, JAVA_HOME=JRE, TEMP=TMP, TMP=TMP, TMPDIR=TMP, JAVA_TOOL_OPTIONS="-Djava.io.tmpdir=" + TMP)
                noise = ("process group affinity", "Picked up JAVA_TOOL_OPTIONS")  # Wine/Winlator'ın zararsız uyarıları
                def flog(l):
                    if not any(n in l for n in noise): log(l)
                code = -1
                for attempt in (1, 2, 3):
                    shutil.rmtree(out, ignore_errors=True)
                    if attempt > 1:
                        log("[Hazırlık] Başarısız oldu, tekrar deneniyor (%d/3)…" % attempt); setp("Tekrar deneniyor (%d/3)… birkaç dakika" % attempt, 0.6)
                    code = run_cmd([prep_exe(), "--server", "--server-jar", JARF, "--root", os.path.join(ENG, "root"), "--output", out, "--java-home", JRE], flog, cwd=ENG, env=env)
                    if code == 0 and os.path.isfile(os.path.join(out, RES_MARK)): break
                    try:
                        ld = os.path.join(APP, "prepare-logs"); shutil.rmtree(ld, ignore_errors=True); os.makedirs(ld)
                        for fn in os.listdir(out):
                            if fn.endswith(".log"):
                                shutil.copy(os.path.join(out, fn), ld)
                                if fn.startswith("command-registries"):
                                    log("---- %s (son satırlar) ----" % fn)
                                    for l in open(os.path.join(out, fn), encoding="utf-8", errors="replace").read().splitlines()[-60:]: flog(l)
                    except Exception as e2: log("[log kopyalanamadı] %s" % e2)
                if code != 0 or not os.path.isfile(os.path.join(out, RES_MARK)):
                    shutil.rmtree(out, ignore_errors=True)
                    raise RuntimeError("Oyun dosyası hazırlama 3 denemede de başarısız (kod %s). Kayıtlar: %s" % (code, os.path.join(APP, "prepare-logs")))
                shutil.rmtree(RES, ignore_errors=True); os.replace(out, RES); shutil.rmtree(TMP, ignore_errors=True)
            if not inited():
                cc = cfg()
                write_props({"server-port": str(pt), "online-mode": "false", "white-list": "true", "enforce-whitelist": "true",
                             "motd": cc.get("motd", "Pocket MCR"), "max-players": cc.get("max_players", "10"), "view-distance": cc.get("view_distance", "8"),
                             "level-name": "world"})
                with open(os.path.join(SRV, "eula.txt"), "w") as f: f.write("eula=true\n")
                u = offline_uuid(owner)
                jsave("whitelist.json", [{"uuid": u, "name": owner}])
                jsave("ops.json", [{"uuid": u, "name": owner, "level": 4, "bypassesPlayerLimit": False}])
            log("[Tamam] Hazır. Başlat'a basabilirsiniz.")
            setp("Hazır", 1.0)
        run_bg(work, "Kurulum tamam, Başlat'a basabilirsiniz", None, "Kurulum başlıyor…")

    # ---- başlat / durdur ----
    def start_server():
        if srv.running or not ready(): return
        kill_orphan()
        pt = cur_port()
        if not port_free(pt):
            new = find_free_port(25565)
            if new == pt: new = find_free_port(pt + 1)
            c = cfg(); c["port"] = str(new); save_cfg(c)
            messagebox.showinfo("Port dolu", "Port %d başka bir programda açık. Boş port bulundu: %d (Profil'e kaydedildi)." % (pt, new))
            pt = new
        write_props({"server-port": str(pt)})
        S["ready"] = False; S["prog"] = 0.0
        try: srv.start(pt)
        except Exception as e: messagebox.showerror("Pocket MCR", str(e)); return
        log("[Pocket MCR] Sunucu başlatılıyor…")
    def toggle():
        if busy["v"]: return
        if srv.running: srv.stop(); notify("Sunucu durduruluyor…")
        elif not ready(): setup()
        else: start_server()
    topbtn.configure(command=toggle); herobtn.configure(command=toggle)

    # =================== 1 KONSOL ===================
    p1 = pages[1]
    tb = tk.Frame(p1, bg=BG); tb.pack(fill="x", padx=12, pady=(12, 6))
    cons = tk.Text(p1, bg=DARK, fg=FG, insertbackground=FG, font=("Consolas", 10), state="disabled", wrap="none", relief="flat", highlightbackground=LINE, highlightthickness=1)
    follow = tk.BooleanVar(value=True)
    def get_log(): return cons.get("1.0", "end-1c")
    def save_log():
        f = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="pocketmcr-gunluk.txt")
        if f:
            with open(f, "w", encoding="utf-8") as fh: fh.write(get_log())
    def clear_log(): cons.configure(state="normal"); cons.delete("1.0", "end"); cons.configure(state="disabled")
    for t, f in [("Kopyala", lambda: clip(get_log())), ("Dosyaya kaydet", save_log), ("Temizle", clear_log), ("Sunucu klasörü", lambda: open_dir(SRV))]: ttk.Button(tb, text=t, command=f).pack(side="left", padx=(0, 6))
    ttk.Checkbutton(tb, text="Otomatik kaydır", variable=follow, style="Bg.TCheckbutton").pack(side="left", padx=6)
    cmd = tk.StringVar(); ce = ttk.Entry(p1, textvariable=cmd); ce.pack(side="bottom", fill="x", padx=12, pady=10)
    cons.pack(fill="both", expand=True, padx=12)
    cons.tag_configure("a", foreground=T["acc"]); cons.tag_configure("e", foreground=RED); cons.tag_configure("w", foreground=AMBER)
    def sendcmd(_=None):
        if cmd.get().strip(): srv.send(cmd.get().strip()); cmd.set("")
    ce.bind("<Return>", sendcmd)
    def put(l):
        tag = "e" if ("ERROR" in l or "Exception" in l) else "w" if "WARN" in l else "a" if l.startswith("[Pocket MCR]") else None
        cons.configure(state="normal"); cons.insert("end", l + "\n", tag or ())
        if int(cons.index("end-1c").split(".")[0]) > 3000: cons.delete("1.0", "500.0")
        cons.configure(state="disabled")
        if follow.get(): cons.see("end")

    # =================== 2 OYUNCULAR ===================
    p2 = scroll_frame(pages[2]); p2.columnconfigure(0, weight=1); p2.columnconfigure(1, weight=1)
    def listbox(parent, h=8):
        lb = tk.Listbox(parent, bg=DARK, fg=FG, selectbackground=T["deep"], selectforeground=T["acc"], activestyle="none", relief="flat", highlightthickness=0, height=h, exportselection=False, font=(F, 11))
        R(lb, selectbackground="deep", selectforeground="acc"); return lb
    pc = card(p2); pc.grid(row=0, column=0, sticky="nsew", padx=(14, 6), pady=14)
    eyebrow(pc, "ÇEVRİMİÇİ OYUNCULAR").pack(fill="x", padx=14, pady=(12, 6)); onl = listbox(pc, 12); onl.pack(fill="both", expand=True, padx=14, pady=(0, 14))
    right = tk.Frame(p2, bg=BG); right.grid(row=0, column=1, sticky="nsew", padx=(6, 14), pady=14)
    def name_list(parent, head, file, op, extra=None):
        cf = card(parent); cf.pack(fill="x", pady=(0, 8))
        eyebrow(cf, head).pack(fill="x", padx=14, pady=(12, 6))
        if extra: extra(cf)
        lb = listbox(cf, 5); lb.pack(fill="x", padx=14)
        rw = tk.Frame(cf, bg=PANEL); rw.pack(fill="x", padx=14, pady=10); nv = tk.StringVar(); ne = ttk.Entry(rw, textvariable=nv, width=16); ne.pack(side="left")
        def fill():
            lb.delete(0, "end")
            for e in jlist(file): lb.insert("end", e.get("name", ""))
        def add(_=None):
            n = nv.get().strip()
            if not inited(): messagebox.showinfo("Pocket MCR", "Önce Sunucu sayfasından kurulumu yapın."); return
            if not re.fullmatch(r"[A-Za-z0-9_]{3,16}", n): messagebox.showinfo("Pocket MCR", "Oyuncu adı: 3-16 harf, rakam, _"); return
            list_add(file, n, op)
            if srv.running: srv.send("whitelist reload") if not op else notify("Operatör değişikliği sunucu yeniden başlatılınca geçerli olur")
            nv.set(""); fill()
        def rem():
            s = lb.curselection()
            if not s: return
            n = lb.get(s[0]); list_remove(file, n)
            if srv.running: srv.send("whitelist reload") if not op else notify("Operatör değişikliği sunucu yeniden başlatılınca geçerli olur")
            fill()
        ne.bind("<Return>", add)
        ttk.Button(rw, text="Ekle", command=add).pack(side="left", padx=6); ttk.Button(rw, text="Çıkar", command=rem).pack(side="left")
        return fill
    wlon = tk.BooleanVar()
    def wl_toggle():
        if not inited(): return
        v = "true" if wlon.get() else "false"
        write_props({"white-list": v, "enforce-whitelist": v})
        notify("İzin listesi %s (sunucu yeniden başlatılınca geçerli olur)" % ("açık" if wlon.get() else "kapalı"))
    wl_fill = name_list(right, "İZİN LİSTESİ (WHITELIST)", "whitelist.json", False,
                        lambda cf: ttk.Checkbutton(cf, text="İzin listesi açık (kapalıyken herkes girebilir)", variable=wlon, command=wl_toggle).pack(anchor="w", padx=14, pady=(0, 6)))
    op_fill = name_list(right, "OPERATÖRLER (OP)", "ops.json", True)
    rq = card(right); rq.pack(fill="x", pady=(0, 8))
    eyebrow(rq, "İZİN LİSTESİ İSTEKLERİ (For Players)").pack(fill="x", padx=14, pady=(12, 6)); rql = listbox(rq, 3); rql.pack(fill="x", padx=14)
    rqr = tk.Frame(rq, bg=PANEL); rqr.pack(fill="x", padx=14, pady=10)
    def req_fill():
        rql.delete(0, "end")
        for n in S["reqs"]: rql.insert("end", n)
    def req_ok():
        s = rql.curselection()
        if not s: return
        n = rql.get(s[0]); list_add("whitelist.json", n)
        if srv.running: srv.send("whitelist reload")
        S["reqs"].remove(n); req_fill(); wl_fill(); notify("%s izin listesine eklendi" % n)
    def req_no():
        s = rql.curselection()
        if s: S["reqs"].remove(rql.get(s[0])); req_fill()
    ttk.Button(rqr, text="Kabul et", style="Acc.TButton", command=req_ok).pack(side="left"); ttk.Button(rqr, text="Reddet", command=req_no).pack(side="left", padx=6)
    def r2():
        req_fill(); onl.delete(0, "end")
        for n in sorted(S["players"]): onl.insert("end", n)
        wlon.set(read_props().get("white-list", "true") == "true"); wl_fill(); op_fill()
    refreshers[2] = r2

    # =================== 3 DÜNYA ===================
    p3 = scroll_frame(pages[3])
    wc = card(p3); wc.pack(fill="x", padx=14, pady=14)
    eyebrow(wc, "DÜNYA").pack(fill="x", padx=16, pady=(12, 2))
    wname = tk.Label(wc, text="world", bg=PANEL, fg=FG, font=(F, 15, "bold"), anchor="w"); wname.pack(fill="x", padx=16)
    winfo = L(wc, "", 9, color=MUTED); winfo.pack(fill="x", padx=16)
    wnote = L(wc, "Dünya SRV\\world klasöründedir. Yedeklemeden önce sunucuyu durdurmanız (ya da Dünyayı kaydet'e basmanız) önerilir.", 9, color=MUTED, wraplength=700, justify="left"); wnote.pack(fill="x", padx=16, pady=(2, 0))
    wb = tk.Frame(wc, bg=PANEL); wb.pack(fill="x", padx=16, pady=(10, 14))
    def need_stopped():
        if srv.running: messagebox.showinfo("Pocket MCR", "Önce sunucuyu durdurun."); return False
        if busy["v"]: return False
        return True
    def exp_world():
        if not world_ok(): messagebox.showinfo("Pocket MCR", "Dünya henüz üretilmemiş (sunucuyu bir kez başlatın)."); return
        if srv.running: srv.send("save-all")
        out = filedialog.asksaveasfilename(defaultextension=".zip", initialfile="world-yedek-%s.zip" % time.strftime("%Y%m%d-%H%M"), filetypes=[("Zip", "*.zip")])
        if out: run_bg(lambda: zip_dir(world_dir(), out, "world", prog), "Dünya zip olarak dışa aktarıldı", None, "Dünya yedekleniyor…")
    def imp_world():
        if not need_stopped(): return
        f = filedialog.askopenfilename(filetypes=[("Dünya zip", "*.zip")])
        if not f: return
        if not messagebox.askyesno("Dünyayı içe aktar", "Mevcut dünya 'world.bak-ZAMAN' adıyla yedeğe alınacak ve zip içindeki dünya onun yerine geçecek. Devam edilsin mi?"): return
        def job():
            os.makedirs(TMP, exist_ok=True); import_world_zip(f, prog); log("[Pocket MCR] Dünya içe aktarıldı")
        run_bg(job, "Dünya içe aktarıldı", None, "Dünya içe aktarılıyor…")
    def new_world():
        if not need_stopped(): return
        if not messagebox.askyesno("Yeni dünya", "Mevcut dünya zip olarak yedeğe alınıp SİLİNECEK; sunucu bir sonraki açılışta yeni bir dünya üretecek. Devam edilsin mi?"): return
        if not messagebox.askyesno("Yeni dünya", "Emin misiniz? (Yedek: %s)" % BAK): return
        def job():
            o = new_world_backup(prog); log("[Pocket MCR] Yeni dünya hazır" + (("; yedek: " + o) if o else ""))
        run_bg(job, "Eski dünya yedeklendi ve silindi; yeni dünya sonraki açılışta üretilecek", None, "Eski dünya yedekleniyor…")
    for t, fn, sty in [("Yedekle / dışa aktar (zip)", exp_world, "Acc.TButton"), ("İçe aktar (zip)", imp_world, "TButton"), ("Yeni dünya", new_world, "Del.TButton"), ("Klasörü aç", lambda: open_dir(world_dir() if os.path.isdir(world_dir()) else SRV), "TButton")]:
        ttk.Button(wb, text=t, style=sty, command=fn).pack(side="left", padx=(0, 6))
    bc = card(p3); bc.pack(fill="x", padx=14, pady=(0, 14))
    eyebrow(bc, "ESKİ DÜNYA YEDEKLERİ (world.bak-…)").pack(fill="x", padx=16, pady=(12, 6))
    bl_ = listbox(bc, 4); bl_.pack(fill="x", padx=16)
    br = tk.Frame(bc, bg=PANEL); br.pack(fill="x", padx=16, pady=10)
    def del_bak():
        s = bl_.curselection()
        if not s or not need_stopped(): return
        n = bl_.get(s[0]).split("  ")[0]
        if messagebox.askyesno("Sil", "%s kalıcı olarak silinsin mi? Geri alınamaz." % n):
            shutil.rmtree(os.path.join(SRV, n), ignore_errors=True); r3()
    ttk.Button(br, text="Seçileni sil", style="Del.TButton", command=del_bak).pack(side="left")
    def r3():
        d = world_dir(); sz = mb(dsize(d)) if os.path.isdir(d) else "yok"
        last = time.strftime("%d.%m.%Y %H:%M", time.localtime(os.path.getmtime(os.path.join(d, "level.dat")))) if world_ok() else None
        winfo.configure(text=("%s · son oynanma %s" % (sz, last)) if last else "Henüz üretilmemiş (ilk açılışta oluşur)")
        bl_.delete(0, "end")
        for n in world_backups(): bl_.insert("end", "%s  (%s)" % (n, mb(dsize(os.path.join(SRV, n)))))
    refreshers[3] = r3

    # =================== 4 BAĞLANTI ===================
    p4 = scroll_frame(pages[4])
    cc = card(p4); cc.pack(fill="x", padx=14, pady=14)
    eyebrow(cc, "ADRES").pack(fill="x", padx=16, pady=(12, 2))
    addrv = tk.StringVar(); tk.Label(cc, textvariable=addrv, bg=PANEL, fg=FG, font=(F, 20, "bold"), anchor="w").pack(fill="x", padx=16)
    L(cc, "Aynı Wi-Fi'deki arkadaşlar bu adresle bağlanır. İnternetten bağlanmak için yönlendiricide sunucu portunu (TCP) bu bilgisayara yönlendirin.", 9, color=MUTED, wraplength=700, justify="left").pack(fill="x", padx=16, pady=(4, 8))
    cr = tk.Frame(cc, bg=PANEL); cr.pack(fill="x", padx=16, pady=(0, 14))
    ttk.Button(cr, text="Adresi kopyala", command=lambda: clip(addrv.get())).pack(side="left")
    pubv = tk.StringVar()
    def get_pub():
        def w():
            try: q.put(("pub", http("https://api.ipify.org", 10).read().decode()))
            except Exception: q.put(("pub", "alınamadı"))
        threading.Thread(target=w, daemon=True).start()
    ttk.Button(cr, text="Genel IP'mi göster", command=get_pub).pack(side="left", padx=8); tk.Label(cr, textvariable=pubv, bg=PANEL, fg=MUTED).pack(side="left")
    tc = card(p4); tc.pack(fill="x", padx=14, pady=(0, 14))
    eyebrow(tc, "İNTERNET TÜNELİ (uzaktan bağlantı)").pack(fill="x", padx=16, pady=(12, 2))
    tstate = L(tc, "Kapalı", 10, color=MUTED); tstate.pack(fill="x", padx=16)
    taddr = tk.Label(tc, text="", bg=PANEL, fg=FG, font=(F, 18, "bold"), anchor="w"); taddr.pack(fill="x", padx=16)
    L(tc, "Router ayarı gerekmez. Arkadaşların bu adresle internetten bağlanır. Ücretsiz adres yaklaşık 1 saat geçerlidir; kopunca otomatik yeni adres alınır.", 9, color=MUTED, wraplength=700, justify="left").pack(fill="x", padx=16, pady=(2, 6))
    tr = tk.Frame(tc, bg=PANEL); tr.pack(fill="x", padx=16, pady=(0, 14))
    tbtn = ttk.Button(tr, text="Tüneli aç", style="Acc.TButton"); tbtn.pack(side="left")
    ttk.Button(tr, text="Adresi kopyala", command=lambda: TUN["addr"] and clip(TUN["addr"])).pack(side="left", padx=8)
    tauto = tk.BooleanVar(value=bool(c0.get("tunnel_auto")))
    def set_auto():
        c = cfg(); c["tunnel_auto"] = tauto.get(); save_cfg(c)
    ttk.Checkbutton(tr, text="Sunucu başlayınca otomatik aç", variable=tauto, command=set_auto).pack(side="left", padx=8)
    def tun_toggle():
        if tun.on: tun.stop(); return
        try: tun.start(cur_port())
        except Exception as e: messagebox.showerror("Pocket MCR", str(e))
    tbtn.configure(command=tun_toggle)

    try:
        import tailpc
        TAILH = tailpc.build(p4, dict(card=card, L=L, eyebrow=eyebrow, clip=clip, notify=notify, cfg=cfg, save_cfg=save_cfg,
            running=lambda: srv.running, port=lambda: int(read_props().get("server-port", "25565") or 25565),
            PANEL=PANEL, FG=FG, MUTED=MUTED, AMBER=AMBER, F=F, RED=RED, LINE=LINE, DARK=DARK, ACC=T["acc"], ON=T["on"], root=root,
            exe=pcfix.find_side(),
            dir=os.path.join(APP, "tail")))
    except Exception as e_:
        TAILH = None; L(p4, "Tailscale bölümü yüklenemedi: %s" % e_, 9, color=AMBER).pack(fill="x", padx=14)

    fc = card(p4); fc.pack(fill="x", padx=14, pady=(0, 14))
    fh = tk.Frame(fc, bg=PANEL); fh.pack(fill="x", padx=16, pady=(12, 0))
    eyebrow(fh, "POCKETMC FOR PLAYERS").pack(side="left")
    ron = tk.BooleanVar(value=bool(c0.get("relay_on")))
    def relay_toggle():
        c = cfg(); c["relay_on"] = ron.get(); save_cfg(c)
        if ron.get(): relay.start(); relay_publish(True)
        r5()
    ttk.Checkbutton(fh, text="Açık", variable=ron, command=relay_toggle).pack(side="right")
    L(fc, "Eşleşen oyuncular adresi, duyuruları ve durumu telefonlarına otomatik alır; sohbet edebilir, izin listesi isteyebilirsiniz.", 9, color=MUTED, wraplength=700, justify="left").pack(fill="x", padx=16, pady=(2, 4))
    codev = tk.StringVar(); codel = tk.Label(fc, textvariable=codev, bg=PANEL, font=("Consolas", 18, "bold"), anchor="w"); R(codel, fg="acc"); codel.pack(fill="x", padx=16)
    cr2 = tk.Frame(fc, bg=PANEL); cr2.pack(fill="x", padx=16, pady=6)
    ttk.Button(cr2, text="Kodu kopyala", command=lambda: clip(relay.pair_string())).pack(side="left")
    ttk.Button(cr2, text="Davet metnini kopyala", command=lambda: clip("PocketMC For Players ile eşleş:\nKod: %s\nBağlantı: %s" % (relay.code(), relay.link()))).pack(side="left", padx=6)
    def new_code_btn():
        if messagebox.askyesno("Yeni kod", "Yeni kod üretirsen eski eşleşmelerin hepsi kopar. Devam?"): relay.regen(); r5()
    ttk.Button(cr2, text="Yeni kod", style="Del.TButton", command=new_code_btn).pack(side="left")
    L(fc, "Kod süresiz ve sınırsız kişiyle kullanılabilir. Sadece güvendiğin kişilere ver.", 9, color=AMBER).pack(fill="x", padx=16)
    chl = tk.Text(fc, bg=DARK, fg=FG, height=7, font=(F, 10), state="disabled", relief="flat", highlightbackground=LINE, highlightthickness=1, wrap="word"); chl.pack(fill="x", padx=16, pady=(8, 4))
    chv = tk.StringVar(); che = ttk.Entry(fc, textvariable=chv); che.pack(fill="x", padx=16)
    ingame = tk.BooleanVar(value=bool(c0.get("relay_ingame")))
    def say_fn(cmd_): srv.send(cmd_)
    def add_chat(name, text):
        S["chat"] = (S["chat"] + ["%s %s: %s" % (time.strftime("%H:%M"), name, text)])[-40:]
        chl.configure(state="normal"); chl.delete("1.0", "end"); chl.insert("end", "\n".join(S["chat"])); chl.configure(state="disabled"); chl.see("end")
    def send_chat(_=None):
        t = _clean(chv.get().strip())
        if not t: return
        chv.set(""); add_chat("Sunucu", t)
        threading.Thread(target=lambda: relay.chat("Sunucu", t, say_fn, ingame.get()), daemon=True).start()
    che.bind("<Return>", send_chat)
    fr = tk.Frame(fc, bg=PANEL); fr.pack(fill="x", padx=16, pady=6)
    ttk.Button(fr, text="Mesaj gönder", command=send_chat).pack(side="left")
    def set_ing(): c = cfg(); c["relay_ingame"] = ingame.get(); save_cfg(c)
    ttk.Checkbutton(fr, text="Sohbeti oyun sohbetine de aktar", variable=ingame, command=set_ing).pack(side="left", padx=10)
    annv = tk.StringVar(); ar = tk.Frame(fc, bg=PANEL); ar.pack(fill="x", padx=16, pady=(0, 14)); ttk.Entry(ar, textvariable=annv).pack(side="left", fill="x", expand=True)
    def do_ann():
        t = _clean(annv.get().strip())
        if t: annv.set(""); threading.Thread(target=lambda: relay.announce(t, say_fn if srv.running else None), daemon=True).start(); notify("Duyuru gönderildi")
    ttk.Button(ar, text="Duyur", command=do_ann).pack(side="left", padx=6)
    def relay_publish(force=False):
        if not relay.enabled(): return
        st_ = ("Çalışıyor" if S["ready"] else "Başlıyor…") if srv.running else "Kapalı"
        pct = int(S["prog"] * 100) // 10 * 10 if st_ == "Başlıyor…" else -1
        mx = S["maxp"] or int(read_props().get("max-players", "10") or 10)
        relay.publish(st_, pct, len(S["players"]), mx, "Sunrise", TUN["addr"], int(TUN["exp"] * 1000) if TUN["addr"] else 0, force)
    def r5():
        addrv.set("%s:%d" % (ipv.get(), cur_port()))
        codev.set(relay.pair_string() if ron.get() else "(kapalı)")
        tstate.configure(text=TUN["state"]); taddr.configure(text=TUN["addr"] or ""); tbtn.configure(text="Tüneli kapat" if tun.on else "Tüneli aç", style="Red.TButton" if tun.on else "Acc.TButton")
    refreshers[4] = r5

    # =================== 5 PROFİL ===================
    p5 = scroll_frame(pages[5]); p5.columnconfigure(0, weight=1); p5.columnconfigure(1, weight=1)
    lcol = tk.Frame(p5, bg=BG); lcol.grid(row=0, column=0, sticky="nsew", padx=(14, 6), pady=14)
    rcol = tk.Frame(p5, bg=BG); rcol.grid(row=0, column=1, sticky="nsew", padx=(6, 14), pady=14)
    gc = card(lcol); gc.pack(fill="x", pady=(0, 8)); eyebrow(gc, "GÖRÜNÜM").pack(fill="x", padx=16, pady=(12, 4))
    L(gc, "Vurgu rengi", 9, color=MUTED).pack(fill="x", padx=16)
    sw = tk.Frame(gc, bg=PANEL); sw.pack(fill="x", padx=16, pady=(4, 14))
    def set_accent(n):
        T.update(zip(("acc", "on", "deep"), ACCENTS[n])); c = cfg(); c["accent"] = n; save_cfg(c); retheme(); show(cur["i"])
    for n, (a_, _, _) in ACCENTS.items():
        b = tk.Label(sw, text=n, bg=a_, fg="#0b1210", font=(F, 9, "bold"), padx=12, pady=6, cursor="hand2"); b.pack(side="left", padx=(0, 8)); b.bind("<Button-1>", lambda e, n=n: set_accent(n))
    nf = tk.BooleanVar(value=bool(c0.get("notify", True)))
    def set_notify(): c = cfg(); c["notify"] = nf.get(); save_cfg(c)
    ttk.Checkbutton(gc, text="Windows bildirimleri (pencere arka plandayken)", variable=nf, command=set_notify).pack(anchor="w", padx=16, pady=(0, 12))
    ac = card(lcol); ac.pack(fill="x", pady=(0, 8)); eyebrow(ac, "HAKKINDA").pack(fill="x", padx=16, pady=(12, 4))
    L(ac, "Pocket MCR PC " + VERSION, 11, True).pack(fill="x", padx=16)
    def mk_sc():
        if pcfix.is_installed("Pocket MC R") or not getattr(sys, "frozen", False):
            ok, m = pcfix.make_shortcut("Pocket MC R"); messagebox.showinfo("Pocket MCR", m); return
        ok, m, dst = pcfix.install_self("Pocket MC R", "PocketMCR.exe", APP); messagebox.showinfo("Pocket MCR", m)
        if ok and dst: pcfix.relaunch(dst); root.destroy()
    ttk.Button(ac, text=("Masaüstü kısayolu ekle" if pcfix.is_installed("Pocket MC R") else "Bu bilgisayara kur (kısayol + Başlat menüsü)"), command=mk_sc).pack(anchor="w", padx=16, pady=(4, 0))
    def net_diag(btn=None):
        if btn: btn.configure(state="disabled", text="Denetleniyor…")
        def w():
            t = pcfix.diagnose_text()
            def show():
                if btn: btn.configure(state="normal", text="Ağ tanılama")
                messagebox.showinfo("Ağ tanılama", t)
            root.after(0, show)
        threading.Thread(target=w, daemon=True).start()
    _nb = ttk.Button(ac, text="Ağ tanılama"); _nb.configure(command=lambda: net_diag(_nb)); _nb.pack(anchor="w", padx=16, pady=(4, 0))
    L(ac, "Sunrise tabanlıdır: github.com/sunrise-org/sunrise\nResmî bir Minecraft veya Sunrise ürünü değildir.", 9, color=MUTED, wraplength=380, justify="left").pack(fill="x", padx=16, pady=(2, 8))
    def reinstall():
        if srv.running or busy["v"]: messagebox.showinfo("Pocket MCR", "Önce sunucuyu durdurun / işlemin bitmesini bekleyin."); return
        if messagebox.askyesno("Yeniden kur", "Oyun dosyaları (res) ve Java (jdk25) silinip yeniden indirilecek ve hazırlanacak (birkaç yüz MB, birkaç dakika). Dünyanız etkilenmez. Devam edilsin mi?"):
            setup(wipe=True)
    ttk.Button(ac, text="Motor / JDK'yı yeniden kur", style="Del.TButton", command=reinstall).pack(anchor="w", padx=16, pady=(0, 14))

    sc = card(rcol); sc.pack(fill="x", pady=(0, 8)); eyebrow(sc, "SUNUCU AYARLARI").pack(fill="x", padx=16, pady=(12, 4))
    pv = {k: tk.StringVar() for k in ("port", "motd", "max_players", "view_distance")}
    def field(parent, label, var):
        r = tk.Frame(parent, bg=PANEL); r.pack(fill="x", padx=16, pady=3); L(r, label, 9, color=MUTED, width=22).pack(side="left"); ttk.Entry(r, textvariable=var).pack(side="left", fill="x", expand=True)
    field(sc, "Port", pv["port"]); field(sc, "Sunucu açıklaması (motd)", pv["motd"]); field(sc, "En çok oyuncu", pv["max_players"]); field(sc, "Görüş mesafesi", pv["view_distance"])
    def save_settings():
        if srv.running: messagebox.showinfo("Pocket MCR", "Önce sunucuyu durdurun."); return
        v = {k: x.get().strip() for k, x in pv.items()}
        try: assert 1024 <= int(v["port"]) <= 65535
        except Exception: messagebox.showinfo("Pocket MCR", "Port 1024-65535 arası bir sayı olmalı"); return
        for k, t in (("max_players", "En çok oyuncu"), ("view_distance", "Görüş mesafesi")):
            if not v[k].isdigit() or int(v[k]) < 1: messagebox.showinfo("Pocket MCR", "%s bir sayı olmalı" % t); return
        c = cfg(); c.update(v); save_cfg(c)
        if inited(): write_props({"server-port": v["port"], "motd": v["motd"], "max-players": v["max_players"], "view-distance": v["view_distance"]})
        refresh_all(); notify("Ayarlar kaydedildi")
    ttk.Button(sc, text="Kaydet", style="Acc.TButton", command=save_settings).pack(anchor="w", padx=16, pady=(8, 14))
    def r6():
        c = cfg(); pr_ = read_props()
        pv["port"].set(str(cur_port())); pv["motd"].set(c.get("motd", pr_.get("motd", "Pocket MCR"))); pv["max_players"].set(str(c.get("max_players", pr_.get("max-players", "10")))); pv["view_distance"].set(str(c.get("view_distance", pr_.get("view-distance", "8"))))
    refreshers[5] = r6

    # =================== DÖNGÜ ===================
    def refresh_all():
        run = srv.running; b = busy["v"]; rd = ready()
        if b: txt, col = "Çalışıyor…", AMBER
        elif not rd and not run: txt, col = "Kurulum gerekli", MUTED
        elif run and not S["ready"]: txt, col = "Başlıyor…", AMBER
        elif run: txt, col = "Çalışıyor", T["acc"]
        else: txt, col = "Kapalı", MUTED
        stlbl.configure(text=txt); dot.configure(fg=col); pill.configure(text=txt.upper().replace("…", ""))
        if run: bt, sty = "■ Durdur", "Red.TButton"
        elif not rd: bt, sty = "⬇ Kur", "Acc.TButton"
        else: bt, sty = "▶ Başlat", "Acc.TButton"
        topbtn.configure(text=bt, style=sty, state="disabled" if b else "normal")
        herobtn.configure(text=bt.replace("Durdur", "Sunucuyu durdur").replace("Başlat", "Sunucuyu başlat"), style=sty, state="disabled" if b else "normal")
        herotun.configure(text=("İnternet adresi: %s (kopyalamak için dokun)" % TUN["addr"]) if TUN["addr"] else "")
        herost.configure(text="kurulmadı." if not rd and not run else ("açık." if S["ready"] else "hazırlanıyor…") if run else "hazır.")
        heroaddr.configure(text=("Arkadaşların %s:%d adresinden bağlanabilir." % (ipv.get(), cur_port())) if run else
                           ("Önce Kur'a basın: motor, Java ve oyun dosyaları indirilir." if not rd else "Sunucuyu başlat, arkadaşlarınla oynamaya başla."))
        bar_visible(b or starting())
        if cur["i"] in refreshers: refreshers[cur["i"]]()

    def probe(pt):
        s = socket.socket(); s.settimeout(0.5)
        try:
            if s.connect_ex(("127.0.0.1", pt)) == 0: q.put(("ready",))
        except Exception: pass
        finally: s.close()
    def tick_stats():
        relay_publish()
        if srv.running:
            up = int(time.time() - srv.t0); v_up.configure(text="%d:%02d:%02d" % (up // 3600, up % 3600 // 60, up % 60))
            v_ram.configure(text=("%d MB" % S["rss"]) if S["rss"] else "—"); v_pl.configure(text="%d/%s" % (len(S["players"]), S["maxp"] or read_props().get("max-players", "10")))
            threading.Thread(target=lambda: q.put(("rss", srv.rss_mb())), daemon=True).start()
            if not S["ready"]: threading.Thread(target=probe, args=(cur_port(),), daemon=True).start()
        else: v_up.configure(text="—"); v_ram.configure(text="—"); v_pl.configure(text="—")
        if TUN["addr"] and TUN["exp"]:
            left = int(TUN["exp"] - time.time()); tstate.configure(text="Bağlı · adres yaklaşık %d dk daha geçerli" % max(left // 60, 0))
        root.after(4000, tick_stats)
    def mark_ready():
        if S["ready"] or not srv.running: return
        S["ready"] = True; S["prog"] = 1.0; S["stage"] = "Hazır"
        push("Sunucu hazır", "Oyuna girebilirsiniz"); relay_publish(True); refresh_all()
    def pump():
        try:
            while True:
                m = q.get_nowait(); k = m[0]
                if k == "line":
                    l = m[1]; put(l)
                    mm = re.search(r"\]: (\w{3,16}) joined the game", l)
                    if mm: S["players"].add(mm.group(1)); push("Oyuncu girdi", mm.group(1) + " sunucuya katıldı")
                    mm = re.search(r"\]: (\w{3,16}) left the game", l)
                    if mm: S["players"].discard(mm.group(1))
                    mm = re.search(r"There are (\d+) of a max of (\d+) players online:?\s*(.*)", l)
                    if mm: S["maxp"] = int(mm.group(2)); S["players"] = set(x.strip() for x in mm.group(3).split(",") if x.strip())
                    if re.search(r"Done \(|[Ll]istening on|[Ss]erver (?:is )?(?:ready|started)", l): mark_ready()
                    if cur["i"] == 2: refreshers[2]()
                elif k == "log": put("[Pocket MCR] " + m[1]); notify(m[1])
                elif k == "prog": S["prog"] = m[1]
                elif k == "setp":
                    S["stage"] = m[1]
                    if m[2] is not None: S["prog"] = m[2]
                elif k == "ready": mark_ready()
                elif k == "rss": S["rss"] = m[1]
                elif k == "pub": pubv.set(m[1])
                elif k == "relay":
                    if m[1] == "wl":
                        if m[2] not in S["reqs"] and m[2].lower() not in [e.get("name", "").lower() for e in jlist("whitelist.json")]:
                            S["reqs"].append(m[2]); push("İzin listesi isteği", m[2] + " izin istiyor (Oyuncular sekmesi)")
                            if cur["i"] == 2: refreshers[2]()
                    elif m[1] == "chat":
                        add_chat(m[2], m[3]); push("Oyuncu mesajı - " + m[2], m[3])
                        if ingame.get(): srv.send("say [%s] %s" % (m[2], m[3]))
                elif k == "tun":
                    TUN["state"], TUN["addr"], TUN["exp"] = m[1], m[2], m[3]; log("[Tünel] " + m[1] + (" " + m[2] if m[2] else ""))
                    if m[2]: push("İnternet adresi hazır", m[2]); relay_publish(True)
                    refresh_all()
                elif k == "state":
                    S["players"].clear(); S["rss"] = 0; S["ready"] = False; S["prog"] = 0.0
                    if m[1] and cfg().get("tunnel_auto") and not tun.on:
                        try: tun.start(cur_port())
                        except Exception as e: log("Tünel açılamadı: %s" % e)
                    if not m[1]: S["stage"] = ""; relay_publish(True)
                    refresh_all()
                elif k == "done":
                    busy["v"] = False; S["prog"] = 0.0; notify(m[1] or "Tamam"); refresh_all()
                    if callable(m[2]): m[2]()
                elif k == "err":
                    busy["v"] = False; S["prog"] = 0.0; notify("Hata"); log("[HATA] " + m[1]); refresh_all(); messagebox.showerror("Pocket MCR", m[1])
        except queue.Empty: pass
        root.after(100, pump)

    def on_close():
        if srv.running:
            notify("Sunucu kapatılıyor…"); srv.stop(); t0 = time.time()
            while srv.running and time.time() - t0 < 20:
                try: root.update()
                except Exception: break
                time.sleep(0.1)
            if srv.running: kill_pid(srv.p.pid)
        try: os.remove(PIDF)
        except Exception: pass
        try:
            if TAILH: TAILH["quit"]()
        except Exception: pass
        tun.stop(); relay.stop()
        if relay.enabled():
            th_ = threading.Thread(target=lambda: relay.publish("Kapalı", -1, 0, 0, "Sunrise", None, 0, True), daemon=True); th_.start(); th_.join(3)
        root.destroy()
    root.protocol("WM_DELETE_WINDOW", on_close)
    show(0); refresh_all(); draw_bar(); tick_stats(); pump()
    if relay.enabled(): relay.start()


def main():
    root = tk.Tk(); root.withdraw()
    pcfix.set_icon(root)
    if not terms_gate(root): root.destroy(); return
    root.deiconify(); build_ui(root)
    def _cg(k): return cfg().get(k)
    def _cs(k, v): c = cfg(); c[k] = v; save_cfg(c)
    try:
        if pcfix.offer_install(root, "Pocket MC R", "PocketMCR.exe", _cg, _cs, APP): root.destroy(); return
    except Exception: pass
    pcfix.start_update_check(root, "Pocket MC R", VERSION, "maynamepadric/local-rust-server", "pocketmcr-v", _cg, _cs)
    root.mainloop()


if __name__ == "__main__":
    if single_instance(): main()
    else:
        try:
            r = tk.Tk(); r.withdraw(); messagebox.showinfo("Pocket MCR", "Pocket MCR PC zaten açık."); r.destroy()
        except Exception: pass
