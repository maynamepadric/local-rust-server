# Pocket MCR PC: Sunrise'ın resmi dedicated sunucusunu (sunrise-server) yöneten küçük arayüz.
# Sunrise: https://github.com/sunrise-org/sunrise (PolyForm Shield 1.0.0 + Sunrise Additional Terms 1.0). Resmi bir Sunrise/Minecraft ürünü değildir.
# Motor bu uygulamayla DAĞITILMAZ: Sunrise'ın kendi kurulum betiğiyle, resmi sürümlerinden indirilir.
import os, sys, json, socket, subprocess, threading, time
import tkinter as tk
from tkinter import ttk, messagebox, simpledialog

VERSION = "0.1.4.1"
TAG = ""  # boş = Sunrise'ın güncel Nightly sürümü (şu an kararlı sunucu sürümü yok). Kararlı etiket çıkınca buraya yaz (github.com/sunrise-org/sunrise/releases).
INSTALL_URL = "https://raw.githubusercontent.com/sunrise-org/sunrise/main/packaging/server/install.ps1"
APP = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "PocketMCR")
SUN = os.path.join(APP, "sunrise")
SRV = os.path.join(APP, "server")
CFGF = os.path.join(APP, "config.json")
PIDF = os.path.join(APP, "server.pid")
CF = 0x08000000 if os.name == "nt" else 0  # CREATE_NO_WINDOW
BG, FG, MUTED, ACC = "#101b19", "#e6f0ee", "#8aa39e", "#2fbf9b"

TERMS = (
    "POCKET MCR PC - KULLANICI SÖZLEŞMESİ VE BİLGİLENDİRME\n\n"
    "1. Bu uygulama, bilgisayarınızda kendi Minecraft: Java Edition sunucunuzu çalıştırmanıza yarayan ücretsiz, açık kaynaklı bir araçtır. "
    "Resmî bir Minecraft ürünü değildir; Mojang, Microsoft veya Sunrise ile bağlantılı ya da onlar tarafından onaylanmış değildir.\n\n"
    "2. Motor Sunrise'dır (https://github.com/sunrise-org/sunrise; PolyForm Shield 1.0.0 + Sunrise Additional Terms 1.0). "
    "Bu uygulama motoru içermez ve dağıtmaz: ilk kurulumda Sunrise'ın resmi sürümleri GitHub'dan, kendi kurulum betiğiyle indirilir "
    "(siz onayladıktan sonra). Oyun dosyası (server.jar) Mojang'ın sunucusundan bilgisayarınıza inip orada hazırlanır.\n\n"
    "3. Minecraft: Java Edition'ın resmî ve yasal bir kopyasına sahip olduğunuzu ve Mojang'ın EULA'sına uyacağınızı kabul edersiniz.\n\n"
    "4. Sunucu varsayılan olarak çevrimdışı (online-mode kapalı) çalışır; bu yüzden izin listesini (whitelist) açık tutmanız önerilir. "
    "Sunucunuza girenlerden ve paylaştığınız adresten siz sorumlusunuz.\n\n"
    "5. Kurulum internetten yaklaşık yüz MB'larca veri indirir ve Sunrise'ın kurulum betiği kullanıcı PATH'inize bir klasör ekler. Yönetici izni gerekmez.\n\n"
    "6. Uygulama \"olduğu gibi\" sunulur, garanti yoktur; beta aşamasında veri kaybı olabilir. Şu an Sunrise'ın kararlı bir sunucu sürümü olmadığı için güncel Nightly (deneme) sürümü kurulur; bu sürüm her an değişebilir ve dünyalar sürümler arasında bozulabilir. Dünyalarınızı yedekleyin.\n\n"
    "7. Gizlilik: hesap istenmez, verileriniz bir sunucumuza gönderilmez. İndirme sırasında GitHub ve Mojang IP adresinizi görebilir.\n\n"
    "8. Kabul etmezseniz uygulamayı kullanmayın."
)


def cfg():
    try:
        return json.load(open(CFGF, encoding="utf-8"))
    except Exception:
        return {}

def save_cfg(c):
    os.makedirs(APP, exist_ok=True)
    json.dump(c, open(CFGF, "w", encoding="utf-8"))

def sun(*a):
    return ["cmd", "/c", os.path.join(SUN, "bin", "sunrise-server.cmd")] + [str(x) for x in a]

def installed():
    return os.path.isfile(os.path.join(SUN, "bin", "sunrise-server.cmd"))

def inited():
    return os.path.isfile(os.path.join(SRV, "server.toml"))

def prepared():
    d = os.path.join(SRV, "resources")
    return os.path.isdir(d) and bool(os.listdir(d))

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

def run_cmd(args, on_line):
    """Komutu çalıştırır, çıktıyı satır satır verir, çıkış kodunu döndürür."""
    p = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", creationflags=CF)
    for l in p.stdout: on_line(l.rstrip())
    return p.wait()


class App:
    def __init__(self, root):
        self.r = root; self.proc = None; self.busy = False
        root.title("Pocket MCR PC " + VERSION); root.geometry("760x560"); root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        st = ttk.Style(); st.theme_use("clam")
        st.configure("TNotebook", background=BG); st.configure("TFrame", background=BG)
        st.configure("TLabel", background=BG, foreground=FG); st.configure("TButton", padding=6)
        self.nb = ttk.Notebook(root); self.nb.pack(fill="both", expand=True, padx=8, pady=8)
        self.p1, self.p2, self.p3 = ttk.Frame(self.nb), ttk.Frame(self.nb), ttk.Frame(self.nb)
        self.nb.add(self.p1, text="Sunucu"); self.nb.add(self.p2, text="Oyuncular"); self.nb.add(self.p3, text="Ayarlar")
        self.build_server(); self.build_players(); self.build_settings()
        self.refresh()

    # ---------- genel ----------
    def log(self, s):
        self.r.after(0, lambda: (self.txt.insert("end", s + "\n"), self.txt.see("end")))

    def bg(self, fn, done=None):
        if self.busy: return
        self.busy = True; self.refresh()
        def w():
            try: fn()
            except Exception as e: self.log("[HATA] %s" % e)
            finally:
                self.busy = False
                self.r.after(0, lambda: (self.refresh(), done() if done else None))
        threading.Thread(target=w, daemon=True).start()

    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def refresh(self):
        run = self.running()
        if not installed(): self.status.set("Motor kurulu değil")
        elif not inited() or not prepared(): self.status.set("Sunucu henüz hazırlanmadı")
        else: self.status.set("Çalışıyor" if run else "Durdu")
        self.btn_setup.configure(state="normal" if not self.busy and (not installed() or not inited() or not prepared()) else "disabled")
        self.btn_start.configure(state="normal" if not self.busy and not run and inited() and prepared() else "disabled")
        self.btn_stop.configure(state="normal" if run else "disabled")
        self.addr.set("Adres (aynı ağ): %s:%s" % (local_ip(), self.port()))

    def port(self):
        return cfg().get("port", "25565")

    # ---------- sunucu sekmesi ----------
    def build_server(self):
        top = ttk.Frame(self.p1); top.pack(fill="x", padx=8, pady=8)
        self.status = tk.StringVar(); self.addr = tk.StringVar()
        ttk.Label(top, textvariable=self.status, font=("Segoe UI", 12, "bold")).pack(side="left")
        ttk.Label(top, textvariable=self.addr, foreground=MUTED).pack(side="right")
        bar = ttk.Frame(self.p1); bar.pack(fill="x", padx=8)
        self.btn_setup = ttk.Button(bar, text="Kur / Hazırla", command=self.setup); self.btn_setup.pack(side="left", padx=(0, 6))
        self.btn_start = ttk.Button(bar, text="Başlat", command=self.start); self.btn_start.pack(side="left", padx=(0, 6))
        self.btn_stop = ttk.Button(bar, text="Durdur", command=self.stop); self.btn_stop.pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="Sunucu klasörü", command=lambda: self.open_dir(SRV)).pack(side="left")
        self.txt = tk.Text(self.p1, bg="#0b1412", fg=FG, insertbackground=FG, height=18, wrap="word"); self.txt.pack(fill="both", expand=True, padx=8, pady=8)
        cf = ttk.Frame(self.p1); cf.pack(fill="x", padx=8, pady=(0, 8))
        self.cmd = tk.StringVar(); e = ttk.Entry(cf, textvariable=self.cmd); e.pack(side="left", fill="x", expand=True)
        e.bind("<Return>", lambda ev: self.send())
        ttk.Button(cf, text="Gönder", command=self.send).pack(side="left", padx=(6, 0))

    def open_dir(self, d):
        os.makedirs(d, exist_ok=True)
        try: os.startfile(d)
        except Exception: pass

    def setup(self):
        if not installed():
            if not messagebox.askyesno("Kurulum", "Sunrise'ın resmi sunucusu (%s) GitHub'dan indirilip %s klasörüne kurulacak. Devam edilsin mi?" % (TAG or "güncel Nightly deneme sürümü", SUN)): return
        def work():
            if not installed():
                self.log("[Kurulum] Sunrise indiriliyor…")
                ps = "& ([scriptblock]::Create((irm '%s'))) %s-Dir '%s'" % (INSTALL_URL, ("-Version '%s' " % TAG) if TAG else "", SUN)
                code = run_cmd(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps], self.log)
                if code != 0 or not installed(): raise RuntimeError("Kurulum başarısız (kod %s). İnternet bağlantısını kontrol edin ve tekrar deneyin." % code)
            if not inited():
                self.log("[Hazırlık] Oyun dosyaları hazırlanıyor (birkaç dakika sürebilir)…")
                name = {}
                self.r.after(0, lambda: name.setdefault("n", simpledialog.askstring("Oyuncu adı", "Sizin Minecraft oyuncu adınız (sunucu sahibi/operatör):", parent=self.r)))
                while "n" not in name: time.sleep(0.2)
                nm = (name["n"] or "").strip()
                if not nm: raise RuntimeError("Oyuncu adı gerekli")
                ok = {}
                self.r.after(0, lambda: ok.setdefault("v", messagebox.askyesno("Mojang EULA", "Mojang'ın EULA'sını (https://aka.ms/MinecraftEULA) okudum ve kabul ediyorum.", parent=self.r)))
                while "v" not in ok: time.sleep(0.2)
                if not ok["v"]: raise RuntimeError("EULA kabul edilmedi")
                os.makedirs(SRV, exist_ok=True)
                code = run_cmd(sun("init", "--dir", SRV, "--eula", "--world", "world", "--port", self.port(), "--whitelist", "--player", nm, "--op", nm, "--yes"), self.log)
                if code != 0 or not inited(): raise RuntimeError("Hazırlık başarısız (kod %s)" % code)
                run_cmd(sun("config", "set", "server.online_mode=false", "--dir", SRV), self.log)
                c = cfg(); c["owner"] = nm; save_cfg(c)
            if not prepared():
                self.log("[Hazırlık] Oyun dosyaları hazırlanıyor: Mojang'ın sunucu dosyası indirilir, birkaç dakika sürebilir…")
                out = os.path.join(SRV, "resources")
                code = run_cmd(["cmd", "/c", os.path.join(SUN, "bin", "sunrise-prepare.cmd"), "--server", "--output", out], self.log)
                if code != 0 or not prepared(): raise RuntimeError("Oyun dosyası hazırlama başarısız (kod %s). Günlükteki son satırlara bakın." % code)
            self.log("[Tamam] Hazır. Başlat'a basabilirsiniz.")
        self.bg(work)

    def start(self):
        if self.running() or not inited() or not prepared(): return
        kill_orphan()
        run_cmd(sun("stop", "--dir", SRV), lambda l: None)
        pt = int(self.port())
        if not port_free(pt):
            messagebox.showerror("Port dolu", "Port %d başka bir programda açık. Ayarlar sekmesinden farklı bir port seçin." % pt); return
        self.proc = subprocess.Popen(sun("run", "--dir", SRV), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                     text=True, encoding="utf-8", errors="replace", creationflags=CF)
        try: open(PIDF, "w").write(str(self.proc.pid))
        except Exception: pass
        self.log("[Pocket MCR] Sunucu başlatılıyor…")
        def rd():
            p = self.proc
            for l in p.stdout: self.log(l.rstrip())
            p.wait()
            try: os.remove(PIDF)
            except Exception: pass
            self.log("[Pocket MCR] Sunucu durdu (kod %s)" % p.returncode)
            self.r.after(0, self.refresh)
        threading.Thread(target=rd, daemon=True).start(); self.refresh()

    def send(self, c=None):
        c = c if c is not None else self.cmd.get().strip()
        if not c or not self.running(): return
        try: self.proc.stdin.write(c + "\n"); self.proc.stdin.flush()
        except Exception: pass
        if c is not None: self.cmd.set("")

    def stop(self):
        if not self.running(): return
        self.send("stop")
        def w():
            for _ in range(40):
                if not self.running(): return
                time.sleep(0.5)
            run_cmd(sun("stop", "--dir", SRV), lambda l: None)
            if self.running(): kill_pid(self.proc.pid)
        threading.Thread(target=w, daemon=True).start()

    # ---------- oyuncular ----------
    def build_players(self):
        f = ttk.Frame(self.p2); f.pack(fill="x", padx=8, pady=8)
        self.pname = tk.StringVar(); ttk.Label(f, text="Oyuncu adı:").pack(side="left")
        ttk.Entry(f, textvariable=self.pname, width=24).pack(side="left", padx=6)
        ttk.Button(f, text="İzin listesine ekle", command=lambda: self.wl("add")).pack(side="left", padx=(0, 6))
        ttk.Button(f, text="Çıkar", command=lambda: self.wl("remove")).pack(side="left", padx=(0, 6))
        ttk.Button(f, text="Listele", command=lambda: self.wl("list")).pack(side="left")
        self.wlon = tk.BooleanVar(value=True)
        ttk.Checkbutton(self.p2, text="İzin listesi (whitelist) açık", variable=self.wlon, command=lambda: self.wl("on" if self.wlon.get() else "off")).pack(anchor="w", padx=8)
        self.pout = tk.Text(self.p2, bg="#0b1412", fg=FG, height=18); self.pout.pack(fill="both", expand=True, padx=8, pady=8)

    def wl(self, act):
        if not inited(): return
        a = ["whitelist", act]
        if act in ("add", "remove"):
            n = self.pname.get().strip()
            if not n: return
            a.append(n)
        a += ["--dir", SRV]
        def w():
            out = []; run_cmd(sun(*a), out.append)
            self.r.after(0, lambda: (self.pout.insert("end", "\n".join(out) + "\n"), self.pout.see("end")))
        threading.Thread(target=w, daemon=True).start()

    # ---------- ayarlar ----------
    def build_settings(self):
        f = ttk.Frame(self.p3); f.pack(fill="x", padx=12, pady=12)
        self.v = {k: tk.StringVar() for k in ("port", "motd", "max_players", "view_distance")}
        c = cfg(); self.v["port"].set(c.get("port", "25565")); self.v["motd"].set(c.get("motd", "Pocket MCR")); self.v["max_players"].set(c.get("max_players", "10")); self.v["view_distance"].set(c.get("view_distance", "8"))
        for i, (k, t) in enumerate((("port", "Port"), ("motd", "Sunucu açıklaması"), ("max_players", "En çok oyuncu"), ("view_distance", "Görüş mesafesi"))):
            ttk.Label(f, text=t).grid(row=i, column=0, sticky="w", pady=4); ttk.Entry(f, textvariable=self.v[k], width=30).grid(row=i, column=1, padx=8)
        ttk.Button(f, text="Kaydet (sunucu durmuşken)", command=self.save_settings).grid(row=5, column=0, columnspan=2, pady=10, sticky="w")
        ttk.Label(self.p3, text="Sunrise ve Pocket MCR hakkında: github.com/sunrise-org/sunrise · Resmi bir Minecraft veya Sunrise ürünü değildir.", foreground=MUTED).pack(anchor="w", padx=12)

    def save_settings(self):
        if self.running(): messagebox.showinfo("Pocket MCR", "Önce sunucuyu durdurun."); return
        c = cfg(); c.update({k: v.get().strip() for k, v in self.v.items()}); save_cfg(c)
        if inited():
            def w():
                for key, k in (("server.port", "port"), ("server.motd", "motd"), ("server.max_players", "max_players"), ("server.view_distance", "view_distance")):
                    run_cmd(sun("config", "set", "%s=%s" % (key, c[k]), "--dir", SRV), self.log)
                self.log("[Ayarlar] kaydedildi")
            self.bg(w)

    def close(self):
        if self.running():
            self.send("stop")
            for _ in range(30):
                if not self.running(): break
                time.sleep(0.5)
            if self.running(): kill_pid(self.proc.pid)
        self.r.destroy()


def terms_gate(root):
    if cfg().get("terms") == 1: return True
    w = tk.Toplevel(root); w.title("Kullanıcı sözleşmesi"); w.geometry("640x520"); w.configure(bg=BG); w.grab_set()
    t = tk.Text(w, wrap="word", bg="#0b1412", fg=FG); t.pack(fill="both", expand=True, padx=10, pady=10)
    t.insert("1.0", TERMS); t.configure(state="disabled")
    ok = tk.BooleanVar(); res = {"v": False}
    cb = ttk.Checkbutton(w, text="Okudum, anladım ve kabul ediyorum", variable=ok, state="disabled"); cb.pack(anchor="w", padx=10)
    b = ttk.Button(w, text="Kabul et ve devam et", state="disabled"); b.pack(pady=8)
    def chk(*_):
        if t.yview()[1] >= 0.99: cb.configure(state="normal")
        b.configure(state="normal" if ok.get() and t.yview()[1] >= 0.99 else "disabled")
        w.after(300, chk)
    def go():
        c = cfg(); c["terms"] = 1; save_cfg(c); res["v"] = True; w.destroy()
    b.configure(command=go); chk()
    root.wait_window(w)
    return res["v"]


def main():
    root = tk.Tk(); root.withdraw()
    if not terms_gate(root): root.destroy(); return
    root.deiconify(); App(root); root.mainloop()


if __name__ == "__main__":
    if single_instance(): main()
    else:
        try:
            r = tk.Tk(); r.withdraw(); messagebox.showinfo("Pocket MCR", "Pocket MCR PC zaten açık."); r.destroy()
        except Exception: pass
