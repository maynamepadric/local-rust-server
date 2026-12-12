# Pocket MCR PC: Sunrise v0.9.1 tabanlı motoru (bizim derlememiz) Windows'ta çalıştıran küçük arayüz.
# Sunrise: https://github.com/sunrise-org/sunrise (PolyForm Shield 1.0.0 + Sunrise Additional Terms 1.0). Resmi bir Sunrise/Minecraft ürünü değildir.
# Motor bu exe'nin içinde DEĞİL: kullanıcı onayladıktan sonra github.com/maynamepadric/local-rust-server sürümünden indirilir.
import os, sys, json, socket, subprocess, threading, time, hashlib, shutil, zipfile, urllib.request, uuid
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

VERSION = "0.1.4.1"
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

BG, PANEL, FG, MUTED, ACC, ACC2, RED, LINE = "#0f1a18", "#16241f", "#e6f0ee", "#8aa39e", "#2fbf9b", "#27a584", "#e5584f", "#223530"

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
    try: return json.load(open(CFGF, encoding="utf-8"))
    except Exception: return {}

def save_cfg(c):
    os.makedirs(APP, exist_ok=True)
    json.dump(c, open(CFGF, "w", encoding="utf-8"))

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
        for l in open(os.path.join(SRV, "server.properties"), encoding="utf-8"):
            if "=" in l and not l.startswith("#"):
                k, v = l.rstrip("\n").split("=", 1); d[k] = v
    except Exception: pass
    return d

def write_props(d):
    os.makedirs(SRV, exist_ok=True)
    with open(os.path.join(SRV, "server.properties"), "w", encoding="utf-8") as f:
        for k, v in d.items(): f.write("%s=%s\n" % (k, v))

def jload(n):
    try: return json.load(open(os.path.join(SRV, n), encoding="utf-8"))
    except Exception: return []

def jsave(n, v):
    os.makedirs(SRV, exist_ok=True)
    json.dump(v, open(os.path.join(SRV, n), "w", encoding="utf-8"), indent=2)

def download(url, dest, cb, sha256=None, sha1=None):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    req = urllib.request.Request(url, headers={"User-Agent": "PocketMCR-PC/" + VERSION})
    h256, h1 = hashlib.sha256(), hashlib.sha1()
    with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
        total = int(r.headers.get("Content-Length") or 0); got = 0; last = 0
        while True:
            b = r.read(256 * 1024)
            if not b: break
            f.write(b); h256.update(b); h1.update(b); got += len(b)
            if total and time.time() - last > 0.3: cb(got / total); last = time.time()
    if sha256 and h256.hexdigest() != sha256: os.remove(tmp); raise RuntimeError("İndirilen dosya doğrulanamadı (sha256). Tekrar deneyin.")
    if sha1 and h1.hexdigest() != sha1: os.remove(tmp); raise RuntimeError("İndirilen dosya doğrulanamadı (sha1). Tekrar deneyin.")
    os.replace(tmp, dest); cb(1.0)


# ---------- arayüz ----------
class App:
    def __init__(self, root):
        self.r = root; self.proc = None; self.busy = False
        root.title("Pocket MCR PC " + VERSION); root.geometry("820x600"); root.minsize(700, 480); root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.style()
        self.status = tk.StringVar(); self.addr = tk.StringVar(); self.step = tk.StringVar()
        self.header(); self.progress()
        self.nb = ttk.Notebook(root); self.nb.pack(fill="both", expand=True, padx=14, pady=(4, 14))
        self.p1, self.p2, self.p3 = ttk.Frame(self.nb), ttk.Frame(self.nb), ttk.Frame(self.nb)
        self.nb.add(self.p1, text="  Konsol  "); self.nb.add(self.p2, text="  Oyuncular  "); self.nb.add(self.p3, text="  Ayarlar  ")
        self.build_console(); self.build_players(); self.build_settings()
        self.refresh(); self.tick()

    def style(self):
        st = ttk.Style(); st.theme_use("clam")
        st.configure(".", background=BG, foreground=FG, fieldbackground=PANEL, bordercolor=LINE, lightcolor=LINE, darkcolor=LINE, font=("Segoe UI", 10))
        st.configure("TFrame", background=BG); st.configure("TLabel", background=BG, foreground=FG)
        st.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
        st.configure("TNotebook.Tab", background=BG, foreground=MUTED, padding=(14, 8), borderwidth=0)
        st.map("TNotebook.Tab", background=[("selected", PANEL)], foreground=[("selected", ACC)])
        st.configure("TButton", background=PANEL, foreground=FG, padding=(12, 7), borderwidth=0, focusthickness=0)
        st.map("TButton", background=[("active", LINE), ("disabled", BG)], foreground=[("disabled", "#4d625d")])
        st.configure("Acc.TButton", background=ACC, foreground="#07130f", font=("Segoe UI", 11, "bold"), padding=(20, 9))
        st.map("Acc.TButton", background=[("active", ACC2), ("disabled", LINE)], foreground=[("disabled", "#4d625d")])
        st.configure("Red.TButton", background=RED, foreground="#ffffff", font=("Segoe UI", 11, "bold"), padding=(20, 9))
        st.map("Red.TButton", background=[("active", "#c94840"), ("disabled", LINE)])
        st.configure("TEntry", fieldbackground=PANEL, foreground=FG, insertcolor=FG, padding=6, borderwidth=0)
        st.configure("TCheckbutton", background=BG, foreground=FG)
        st.map("TCheckbutton", background=[("active", BG)])
        st.configure("Horizontal.TProgressbar", background=ACC, troughcolor=PANEL, borderwidth=0, thickness=6)
        st.configure("Treeview", background=PANEL, fieldbackground=PANEL, foreground=FG, borderwidth=0, rowheight=26)
        st.map("Treeview", background=[("selected", LINE)])

    def header(self):
        h = ttk.Frame(self.r); h.pack(fill="x", padx=14, pady=(14, 8))
        left = ttk.Frame(h); left.pack(side="left")
        ttk.Label(left, text="Pocket MCR", font=("Segoe UI", 18, "bold")).pack(anchor="w")
        row = ttk.Frame(left); row.pack(anchor="w")
        self.dot = tk.Canvas(row, width=12, height=12, bg=BG, highlightthickness=0); self.dot.pack(side="left", pady=2)
        self.dotc = self.dot.create_oval(2, 2, 10, 10, fill=MUTED, outline="")
        ttk.Label(row, textvariable=self.status, foreground=MUTED).pack(side="left", padx=(6, 0))
        right = ttk.Frame(h); right.pack(side="right")
        self.btn = ttk.Button(right, text="Kur", style="Acc.TButton", command=self.main_action); self.btn.pack(anchor="e")
        a = ttk.Frame(right); a.pack(anchor="e", pady=(6, 0))
        ttk.Label(a, textvariable=self.addr, foreground=MUTED).pack(side="left")
        ttk.Button(a, text="Kopyala", command=self.copy_addr).pack(side="left", padx=(8, 0))

    def progress(self):
        f = ttk.Frame(self.r); f.pack(fill="x", padx=14)
        self.pb = ttk.Progressbar(f, maximum=1.0, mode="determinate"); self.pb.pack(fill="x")
        ttk.Label(f, textvariable=self.step, foreground=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(2, 4))

    def log(self, s):
        self.r.after(0, lambda: (self.txt.insert("end", s + "\n"), self.txt.see("end")))

    def setp(self, text, frac=None):
        def f():
            self.step.set(text)
            if frac is not None: self.pb["value"] = frac
        self.r.after(0, f)

    def bg(self, fn):
        if self.busy: return
        self.busy = True; self.refresh()
        def w():
            try: fn()
            except Exception as e: self.log("[HATA] %s" % e); self.setp("Hata: %s" % e, 0)
            finally:
                self.busy = False
                self.r.after(0, self.refresh)
        threading.Thread(target=w, daemon=True).start()

    def running(self): return self.proc is not None and self.proc.poll() is None
    def port(self): return str(cfg().get("port", "25565"))

    def refresh(self):
        run = self.running()
        if self.busy: txt, col = "Çalışıyor…", "#e0b040"
        elif not ready(): txt, col = "Kurulum gerekli", MUTED
        elif run: txt, col = "Sunucu çalışıyor", ACC
        else: txt, col = "Sunucu durdu", MUTED
        self.status.set(txt); self.dot.itemconfig(self.dotc, fill=col)
        if run: self.btn.configure(text="Durdur", style="Red.TButton", state="normal")
        elif not ready(): self.btn.configure(text="Kur", style="Acc.TButton", state="disabled" if self.busy else "normal")
        else: self.btn.configure(text="Başlat", style="Acc.TButton", state="disabled" if self.busy else "normal")
        self.addr.set("%s:%s" % (local_ip(), self.port()))

    def tick(self):
        self.refresh() if not self.busy else None
        self.r.after(3000, self.tick)

    def copy_addr(self):
        self.r.clipboard_clear(); self.r.clipboard_append(self.addr.get()); self.step.set("Adres kopyalandı")

    def main_action(self):
        if self.running(): self.stop()
        elif not ready(): self.setup()
        else: self.start()

    # ---------- konsol ----------
    def build_console(self):
        self.txt = tk.Text(self.p1, bg="#0b1412", fg="#cfe3de", insertbackground=FG, wrap="word", borderwidth=0, font=("Consolas", 10), padx=10, pady=8)
        sb = ttk.Scrollbar(self.p1, command=self.txt.yview); self.txt.configure(yscrollcommand=sb.set)
        cf = ttk.Frame(self.p1); cf.pack(side="bottom", fill="x", padx=8, pady=8)
        self.cmd = tk.StringVar(); e = ttk.Entry(cf, textvariable=self.cmd); e.pack(side="left", fill="x", expand=True, ipady=3)
        e.bind("<Return>", lambda ev: self.send())
        ttk.Button(cf, text="Gönder", command=self.send).pack(side="left", padx=(8, 0))
        ttk.Button(cf, text="Sunucu klasörü", command=lambda: self.open_dir(SRV)).pack(side="left", padx=(8, 0))
        sb.pack(side="right", fill="y"); self.txt.pack(fill="both", expand=True)

    def open_dir(self, d):
        os.makedirs(d, exist_ok=True)
        try: os.startfile(d)
        except Exception: pass

    # ---------- kurulum ----------
    def setup(self):
        c = cfg()
        if not c.get("owner"):
            nm = simpledialog.askstring("Oyuncu adı", "Sizin Minecraft oyuncu adınız (sunucu sahibi / operatör):", parent=self.r)
            nm = (nm or "").strip()
            if not nm: return
            if not messagebox.askyesno("Mojang EULA", "Mojang'ın EULA'sını (https://aka.ms/MinecraftEULA) okudum ve kabul ediyorum.", parent=self.r): return
            c["owner"] = nm; save_cfg(c)
        owner = c["owner"]

        def work():
            if not engine_ok():
                self.log("[Kurulum] Motor indiriliyor (yaklaşık 60 MB)…")
                z = os.path.join(APP, "engine.zip")
                download(ENG_URL, z, lambda f: self.setp("Motor indiriliyor… %d%%" % (f * 100), f * 0.2), sha256=ENG_SHA256)
                self.setp("Motor açılıyor…", 0.2)
                shutil.rmtree(ENG, ignore_errors=True)
                with zipfile.ZipFile(z) as zf: zf.extractall(ENG)
                open(os.path.join(ENG, ".tag"), "w").write(ENG_TAG)
                os.remove(z)
                shutil.rmtree(RES, ignore_errors=True)  # motor değiştiyse oyun dosyaları yeniden hazırlanır
            [shutil.rmtree(os.path.join(APP, d), ignore_errors=True) for d in ("jre", "jre25")]  # eski Java
            if not os.path.isfile(java_exe()):
                self.log("[Kurulum] Java 25 (Eclipse Temurin JDK, yaklaşık 200 MB) indiriliyor…")
                z = os.path.join(APP, "jre.zip")
                download(JRE_URL, z, lambda f: self.setp("Java indiriliyor… %d%%" % (f * 100), 0.2 + f * 0.2))
                self.setp("Java açılıyor…", 0.4)
                t = os.path.join(APP, "jre.tmp"); shutil.rmtree(t, ignore_errors=True)
                with zipfile.ZipFile(z) as zf: zf.extractall(t)
                top = [os.path.join(t, d) for d in os.listdir(t)]
                src = next((p for p in top if os.path.isfile(os.path.join(p, "bin", "java.exe"))), None)
                if not src: raise RuntimeError("Java paketi beklenmedik biçimde.")
                shutil.rmtree(JRE, ignore_errors=True); shutil.move(src, JRE); shutil.rmtree(t, ignore_errors=True); os.remove(z)
            if not prepared():
                if not os.path.isfile(JARF):
                    self.log("[Kurulum] Mojang sunucu dosyası indiriliyor…")
                    download(JAR_URL, JARF, lambda f: self.setp("server.jar indiriliyor… %d%%" % (f * 100), 0.4 + f * 0.15), sha1=JAR_SHA1)
                self.log("[Hazırlık] Oyun dosyaları hazırlanıyor (birkaç dakika sürebilir)…")
                self.setp("Oyun dosyaları hazırlanıyor… (birkaç dakika)", 0.6)
                os.makedirs(TMP, exist_ok=True)
                out = RES + ".tmp"; shutil.rmtree(out, ignore_errors=True)
                env = dict(os.environ, JAVA_HOME=JRE, TEMP=TMP, TMP=TMP, TMPDIR=TMP, JAVA_TOOL_OPTIONS="-Djava.io.tmpdir=" + TMP)
                code = run_cmd([prep_exe(), "--server", "--server-jar", JARF, "--root", os.path.join(ENG, "root"), "--output", out, "--java-home", JRE], self.log, cwd=ENG, env=env)
                if code != 0 or not os.path.isfile(os.path.join(out, RES_MARK)):
                    try:
                        ld = os.path.join(APP, "prepare-logs"); shutil.rmtree(ld, ignore_errors=True); os.makedirs(ld)
                        for fn in os.listdir(out):
                            if fn.endswith(".log"):
                                shutil.copy(os.path.join(out, fn), ld)
                                if fn.startswith("command-registries"):
                                    self.log("---- %s (son satırlar) ----" % fn)
                                    for l in open(os.path.join(out, fn), encoding="utf-8", errors="replace").read().splitlines()[-30:]: self.log(l)
                    except Exception as e2: self.log("[log kopyalanamadı] %s" % e2)
                    shutil.rmtree(out, ignore_errors=True)
                    raise RuntimeError("Oyun dosyası hazırlama başarısız (kod %s). Konsoldaki son satırlara bakın." % code)
                shutil.rmtree(RES, ignore_errors=True); os.replace(out, RES); shutil.rmtree(TMP, ignore_errors=True)
            if not inited():
                p = {"server-port": self.port(), "online-mode": "false", "white-list": "true", "enforce-whitelist": "true",
                     "motd": cfg().get("motd", "Pocket MCR"), "max-players": cfg().get("max_players", "10"), "view-distance": cfg().get("view_distance", "8"),
                     "level-name": "world"}
                write_props(p)
                open(os.path.join(SRV, "eula.txt"), "w").write("eula=true\n")
                u = offline_uuid(owner)
                jsave("whitelist.json", [{"uuid": u, "name": owner}])
                jsave("ops.json", [{"uuid": u, "name": owner, "level": 4, "bypassesPlayerLimit": False}])
            self.log("[Tamam] Hazır. Başlat'a basabilirsiniz.")
            self.setp("Hazır", 1.0)
        self.bg(work)

    # ---------- çalıştırma ----------
    def start(self):
        if self.running() or not ready(): return
        kill_orphan()
        pt = int(self.port())
        if not port_free(pt):
            messagebox.showerror("Port dolu", "Port %d başka bir programda açık. Ayarlar sekmesinden farklı bir port seçin." % pt); return
        p = read_props(); p["server-port"] = str(pt); write_props(p)
        self.proc = subprocess.Popen([eng_exe(), "--resources", RES, "--dedicated", "--nogui", "--port", str(pt)], cwd=SRV, stdin=subprocess.PIPE,
                                     stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", creationflags=CF)
        try: open(PIDF, "w").write(str(self.proc.pid))
        except Exception: pass
        self.log("[Pocket MCR] Sunucu başlatılıyor…"); self.setp("Sunucu çalışıyor", 0)
        def rd():
            pr = self.proc
            for l in pr.stdout: self.log(l.rstrip())
            pr.wait()
            try: os.remove(PIDF)
            except Exception: pass
            self.log("[Pocket MCR] Sunucu durdu (kod %s)" % pr.returncode)
            self.r.after(0, self.refresh)
        threading.Thread(target=rd, daemon=True).start(); self.refresh()

    def send(self, c=None):
        user = c is None
        c = (self.cmd.get().strip() if user else c)
        if not c or not self.running(): return
        try: self.proc.stdin.write(c + "\n"); self.proc.stdin.flush()
        except Exception: pass
        if user: self.cmd.set("")

    def stop(self):
        if not self.running(): return
        self.send("stop")
        def w():
            for _ in range(40):
                if not self.running(): return
                time.sleep(0.5)
            if self.running(): kill_pid(self.proc.pid)
        threading.Thread(target=w, daemon=True).start()

    # ---------- oyuncular ----------
    def build_players(self):
        f = ttk.Frame(self.p2); f.pack(fill="x", padx=10, pady=10)
        self.pname = tk.StringVar(); ttk.Label(f, text="Oyuncu adı").pack(side="left")
        e = ttk.Entry(f, textvariable=self.pname, width=24); e.pack(side="left", padx=8, ipady=3); e.bind("<Return>", lambda ev: self.wl_add())
        ttk.Button(f, text="Ekle", command=self.wl_add).pack(side="left", padx=(0, 6))
        ttk.Button(f, text="Seçileni çıkar", command=self.wl_remove).pack(side="left")
        self.wlon = tk.BooleanVar(value=read_props().get("white-list", "true") == "true")
        ttk.Checkbutton(self.p2, text="İzin listesi (whitelist) açık  -  kapalıyken herkes girebilir", variable=self.wlon, command=self.wl_toggle).pack(anchor="w", padx=12)
        self.tree = ttk.Treeview(self.p2, columns=("n",), show="headings", selectmode="browse"); self.tree.heading("n", text="İzinli oyuncular")
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)
        self.wl_load()

    def wl_load(self):
        for i in self.tree.get_children(): self.tree.delete(i)
        for e in jload("whitelist.json"): self.tree.insert("", "end", values=(e.get("name", ""),))

    def wl_add(self):
        n = self.pname.get().strip()
        if not n or not inited(): return
        w = [e for e in jload("whitelist.json") if e.get("name", "").lower() != n.lower()]
        w.append({"uuid": offline_uuid(n), "name": n}); jsave("whitelist.json", w)
        if self.running(): self.send("whitelist reload")
        self.pname.set(""); self.wl_load()

    def wl_remove(self):
        s = self.tree.selection()
        if not s: return
        n = self.tree.item(s[0], "values")[0]
        jsave("whitelist.json", [e for e in jload("whitelist.json") if e.get("name") != n])
        if self.running(): self.send("whitelist reload")
        self.wl_load()

    def wl_toggle(self):
        if not inited(): return
        p = read_props(); v = "true" if self.wlon.get() else "false"
        p["white-list"] = v; p["enforce-whitelist"] = v; write_props(p)
        if self.running(): messagebox.showinfo("Pocket MCR", "Değişiklik sunucu yeniden başlatılınca geçerli olur.")

    # ---------- ayarlar ----------
    def build_settings(self):
        f = ttk.Frame(self.p3); f.pack(fill="x", padx=16, pady=16)
        self.v = {k: tk.StringVar() for k in ("port", "motd", "max_players", "view_distance")}
        c = cfg(); self.v["port"].set(c.get("port", "25565")); self.v["motd"].set(c.get("motd", "Pocket MCR")); self.v["max_players"].set(c.get("max_players", "10")); self.v["view_distance"].set(c.get("view_distance", "8"))
        for i, (k, t) in enumerate((("port", "Port"), ("motd", "Sunucu açıklaması"), ("max_players", "En çok oyuncu"), ("view_distance", "Görüş mesafesi"))):
            ttk.Label(f, text=t).grid(row=i, column=0, sticky="w", pady=6); ttk.Entry(f, textvariable=self.v[k], width=32).grid(row=i, column=1, padx=12, ipady=3)
        ttk.Button(f, text="Kaydet", command=self.save_settings).grid(row=5, column=0, columnspan=2, pady=12, sticky="w")
        ttk.Label(self.p3, text="Sunrise tabanlıdır: github.com/sunrise-org/sunrise  ·  Resmî bir Minecraft veya Sunrise ürünü değildir.", foreground=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=16)

    def save_settings(self):
        if self.running(): messagebox.showinfo("Pocket MCR", "Önce sunucuyu durdurun."); return
        c = cfg(); c.update({k: v.get().strip() for k, v in self.v.items()}); save_cfg(c)
        if inited():
            p = read_props(); p.update({"server-port": c["port"], "motd": c["motd"], "max-players": c["max_players"], "view-distance": c["view_distance"]}); write_props(p)
        self.refresh(); self.step.set("Ayarlar kaydedildi")

    def close(self):
        if self.running():
            self.send("stop")
            for _ in range(30):
                if not self.running(): break
                time.sleep(0.5)
            if self.running(): kill_pid(self.proc.pid)
        self.r.destroy()


def terms_gate(root):
    if cfg().get("terms") == 2 or os.path.isfile(os.path.join(APP, "terms2.ok")): return True
    w = tk.Toplevel(root); w.title("Kullanıcı sözleşmesi"); w.geometry("680x560"); w.configure(bg=BG); w.grab_set()
    ttk.Label(w, text="Kullanıcı sözleşmesi", font=("Segoe UI", 15, "bold")).pack(anchor="w", padx=14, pady=(14, 6))
    t = tk.Text(w, wrap="word", bg="#0b1412", fg=FG, borderwidth=0, padx=12, pady=10, font=("Segoe UI", 10)); t.pack(fill="both", expand=True, padx=14, pady=4)
    t.insert("1.0", TERMS); t.configure(state="disabled")
    ok = tk.BooleanVar(); res = {"v": False}
    ttk.Label(w, text="Kabul düğmesi, metni sonuna kadar kaydırınca açılır.", foreground=MUTED, font=("Segoe UI", 9)).pack(anchor="w", padx=14)
    cb = ttk.Checkbutton(w, text="Okudum, anladım ve kabul ediyorum", variable=ok, state="disabled"); cb.pack(anchor="w", padx=14, pady=4)
    b = ttk.Button(w, text="Kabul et ve devam et", style="Acc.TButton", state="disabled"); b.pack(pady=10)
    def chk(*_):
        end = t.yview()[1] >= 0.99
        if end: cb.configure(state="normal")
        b.configure(state="normal" if ok.get() and end else "disabled")
        w.after(300, chk)
    def go():
        c = cfg(); c["terms"] = 2; save_cfg(c); res["v"] = True; w.destroy()
    b.configure(command=go); chk()
    root.wait_window(w)
    return res["v"]


def main():
    root = tk.Tk(); root.withdraw()
    try: root.iconbitmap(os.path.join(getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__))), "icon.ico"))
    except Exception: pass
    ttk.Style(root).theme_use("clam")
    if not terms_gate(root): root.destroy(); return
    root.deiconify(); App(root); root.mainloop()


if __name__ == "__main__":
    if single_instance(): main()
    else:
        try:
            r = tk.Tk(); r.withdraw(); messagebox.showinfo("Pocket MCR", "Pocket MCR PC zaten açık."); r.destroy()
        except Exception: pass
