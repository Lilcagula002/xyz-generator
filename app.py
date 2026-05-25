import customtkinter as ctk
import json, os, time, secrets, string
from datetime import datetime, timedelta
try:
    import pyperclip
except Exception:
    pyperclip = None

APP_NAME = "xyz_generator"
BASE = os.path.dirname(os.path.abspath(__file__))
STOCK_DIR = os.path.join(BASE, "stock")
OUTPUT_DIR = os.path.join(BASE, "output")
USERS_FILE = os.path.join(BASE, "users.json")
KEYS_FILE = os.path.join(BASE, "keys.json")
STATS_FILE = os.path.join(BASE, "stats.json")
PRODUCTS = ["vpn", "rockstar", "fivem"]
COOLDOWN = 30

os.makedirs(STOCK_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")


def load_json(path, default):
    if not os.path.exists(path):
        save_json(path, default)
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def now_ts():
    return int(time.time())


def fmt_left(expiry):
    if expiry == "lifetime":
        return "lifetime"
    left = int(expiry) - now_ts()
    if left <= 0:
        return "expired"
    d = left // 86400
    h = (left % 86400) // 3600
    m = (left % 3600) // 60
    if d > 0: return f"{d}d {h}h"
    if h > 0: return f"{h}h {m}m"
    return f"{m}m"


def stock_count(product):
    path = os.path.join(STOCK_DIR, f"{product}.txt")
    if not os.path.exists(path):
        return 0
    with open(path, "r", encoding="utf-8") as f:
        return len([x for x in f.read().splitlines() if x.strip()])


def stock_summary():
    available = []
    for product in PRODUCTS:
        count = stock_count(product)
        if count > 0:
            available.append(f"{product.upper()} - {count} online")
    return "\n".join(available) if available else "Nu exista stock online"


def generate_key(duration):
    alphabet = string.ascii_uppercase + string.digits
    raw = ''.join(secrets.choice(alphabet) for _ in range(20))
    return f"XYZ-{raw[:5]}-{raw[5:10]}-{raw[10:15]}-{raw[15:]}-{duration.upper()}"


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("430x690")
        self.resizable(False, False)
        self.current_user = None
        self.current_product_index = 0
        self.last_gen = 0
        self.show_auth()

    def clear(self):
        for w in self.winfo_children():
            w.destroy()

    def card(self):
        frame = ctk.CTkFrame(self, corner_radius=18, fg_color="#111217")
        frame.pack(fill="both", expand=True, padx=18, pady=18)
        return frame

    def show_auth(self):
        self.clear()
        root = self.card()
        ctk.CTkLabel(root, text="⚡ XYZ-GENERATOR", font=("Arial", 25, "bold")).pack(pady=(25, 5))
        ctk.CTkLabel(root, text="Sign in / Log in locker", text_color="#9aa0aa").pack(pady=(0, 20))

        tab = ctk.CTkTabview(root, width=360, height=360)
        tab.pack(pady=10)
        tab.add("Login")
        tab.add("Sign in")
        tab.add("Admin")

        self.login_user = ctk.CTkEntry(tab.tab("Login"), placeholder_text="Username", width=300)
        self.login_pass = ctk.CTkEntry(tab.tab("Login"), placeholder_text="Password", show="*", width=300)
        self.login_key = ctk.CTkEntry(tab.tab("Login"), placeholder_text="Access key", width=300)
        self.login_user.pack(pady=(25, 10)); self.login_pass.pack(pady=10); self.login_key.pack(pady=10)
        ctk.CTkButton(tab.tab("Login"), text="Log in →", width=300, height=42, command=self.login).pack(pady=15)
        self.login_msg = ctk.CTkLabel(tab.tab("Login"), text="", text_color="#ff6868")
        self.login_msg.pack()

        self.reg_user = ctk.CTkEntry(tab.tab("Sign in"), placeholder_text="Username", width=300)
        self.reg_pass = ctk.CTkEntry(tab.tab("Sign in"), placeholder_text="Password", show="*", width=300)
        self.reg_user.pack(pady=(35, 10)); self.reg_pass.pack(pady=10)
        ctk.CTkButton(tab.tab("Sign in"), text="Create account", width=300, height=42, command=self.register).pack(pady=15)
        self.reg_msg = ctk.CTkLabel(tab.tab("Sign in"), text="", text_color="#65d887")
        self.reg_msg.pack()

        self.admin_pass = ctk.CTkEntry(tab.tab("Admin"), placeholder_text="Admin password", show="*", width=300)
        self.admin_pass.pack(pady=(30, 10))
        self.duration = ctk.CTkOptionMenu(tab.tab("Admin"), values=["1d", "7d", "30d", "lifetime"], width=300)
        self.duration.pack(pady=10)
        ctk.CTkButton(tab.tab("Admin"), text="Create key", width=300, height=42, command=self.create_admin_key).pack(pady=15)
        self.admin_box = ctk.CTkTextbox(tab.tab("Admin"), width=300, height=85)
        self.admin_box.pack()

    def register(self):
        u, p = self.reg_user.get().strip(), self.reg_pass.get().strip()
        users = load_json(USERS_FILE, {})
        if len(u) < 3 or len(p) < 3:
            self.reg_msg.configure(text="Minim 3 caractere.", text_color="#ff6868"); return
        if u in users:
            self.reg_msg.configure(text="User deja exista.", text_color="#ff6868"); return
        users[u] = {"password": p, "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"), "generated": 0}
        save_json(USERS_FILE, users)
        self.reg_msg.configure(text="Cont creat. Mergi la Login.", text_color="#65d887")

    def login(self):
        u, p, key = self.login_user.get().strip(), self.login_pass.get().strip(), self.login_key.get().strip()
        users = load_json(USERS_FILE, {})
        keys = load_json(KEYS_FILE, {})
        if u not in users or users[u]["password"] != p:
            self.login_msg.configure(text="Username/parola gresita."); return
        if key not in keys:
            self.login_msg.configure(text="Cheie invalida."); return
        k = keys[key]
        if k.get("used_by") not in [None, "", u]:
            self.login_msg.configure(text="Cheia e folosita de alt cont."); return
        if k["expiry"] != "lifetime" and int(k["expiry"]) <= now_ts():
            self.login_msg.configure(text="Cheia a expirat."); return
        k["used_by"] = u
        keys[key] = k
        save_json(KEYS_FILE, keys)
        self.current_user = u
        self.current_key = key
        self.show_generator()

    def create_admin_key(self):
        if self.admin_pass.get() != "DavidStefy21":
            self.admin_box.delete("1.0", "end"); self.admin_box.insert("end", "Parola admin gresita."); return
        duration = self.duration.get()
        if duration == "lifetime": expiry = "lifetime"
        else: expiry = now_ts() + int(duration.replace("d", "")) * 86400
        key = generate_key(duration)
        keys = load_json(KEYS_FILE, {})
        keys[key] = {"duration": duration, "expiry": expiry, "used_by": None, "created_at": datetime.now().strftime("%Y-%m-%d %H:%M")}
        save_json(KEYS_FILE, keys)
        self.admin_box.delete("1.0", "end"); self.admin_box.insert("end", key)

    def show_generator(self):
        self.clear()
        root = ctk.CTkFrame(self, fg_color="#08090d")
        root.pack(fill="both", expand=True)
        ctk.CTkLabel(root, text="Select the game", anchor="w", text_color="#aeb1bc").pack(fill="x", padx=16, pady=(15, 6))

        nav = ctk.CTkFrame(root, height=82, corner_radius=6, fg_color="#101117")
        nav.pack(fill="x", padx=8)
        nav.pack_propagate(False)
        ctk.CTkButton(nav, text="◀", width=55, fg_color="#101117", hover_color="#1b1d28", command=self.prev_product).pack(side="left", fill="y")
        self.prod_label = ctk.CTkLabel(nav, text=PRODUCTS[self.current_product_index].upper(), font=("Arial", 16, "bold"))
        self.prod_label.pack(side="left", expand=True)
        ctk.CTkButton(nav, text="▶", width=55, fg_color="#101117", hover_color="#1b1d28", command=self.next_product).pack(side="right", fill="y")

        ctk.CTkLabel(root, text="Information about your gen", anchor="w", text_color="#aeb1bc").pack(fill="x", padx=8, pady=(22, 6))
        info = ctk.CTkFrame(root, corner_radius=8, fg_color="#0d0e13", border_width=1, border_color="#171923")
        info.pack(fill="x", padx=8)
        self.reg_label = self.info_row(info, "👥", "Registered Users", "0")
        self.gen_label = self.info_row(info, "▥", "Generated Accounts", "0")
        self.sub_label = self.info_row(info, "♟", "Subscription", "0d")
        self.stock_label = self.info_row(info, "🌐", "Online Stock", "0")

        ctk.CTkLabel(root, text="Stock-uri valabile online", anchor="w", text_color="#aeb1bc").pack(fill="x", padx=8, pady=(14, 5))
        self.stock_names_box = ctk.CTkTextbox(root, width=360, height=72, fg_color="#0d0e13", border_width=1, border_color="#171923")
        self.stock_names_box.pack(padx=8)
        self.stock_names_box.configure(state="disabled")

        self.status = ctk.CTkLabel(root, text="Poti genera 1 cont la 30 secunde", text_color="#aeb1bc")
        self.status.pack(pady=(25, 5))
        self.out = ctk.CTkTextbox(root, width=360, height=95, fg_color="#15161a")
        self.out.pack(pady=5)
        ctk.CTkButton(root, text="Generate  →", height=45, corner_radius=25, fg_color="#ffffff", text_color="#000000", hover_color="#e8e8e8", command=self.generate).pack(side="bottom", fill="x", padx=8, pady=18)
        self.refresh_info()
        self.tick()

    def info_row(self, parent, icon, name, value):
        row = ctk.CTkFrame(parent, fg_color="transparent", height=43)
        row.pack(fill="x", padx=12)
        row.pack_propagate(False)
        ctk.CTkLabel(row, text=icon, width=30).pack(side="left")
        ctk.CTkLabel(row, text=name, anchor="w", text_color="#aeb1bc").pack(side="left", expand=True, fill="x")
        val = ctk.CTkLabel(row, text=value, text_color="#787d8b", font=("Arial", 13, "bold"))
        val.pack(side="right")
        return val

    def current_product(self): return PRODUCTS[self.current_product_index]
    def prev_product(self):
        self.current_product_index = (self.current_product_index - 1) % len(PRODUCTS); self.update_product()
    def next_product(self):
        self.current_product_index = (self.current_product_index + 1) % len(PRODUCTS); self.update_product()
    def update_product(self):
        self.prod_label.configure(text=self.current_product().upper()); self.refresh_info()

    def refresh_info(self):
        users = load_json(USERS_FILE, {})
        stats = load_json(STATS_FILE, {"generated_total": 0})
        keys = load_json(KEYS_FILE, {})
        exp = keys.get(getattr(self, "current_key", ""), {}).get("expiry", 0)
        self.reg_label.configure(text=str(len(users)))
        self.gen_label.configure(text=str(stats.get("generated_total", 0)))
        self.sub_label.configure(text=fmt_left(exp))
        self.stock_label.configure(text=str(stock_count(self.current_product())))
        if hasattr(self, "stock_names_box"):
            self.stock_names_box.configure(state="normal")
            self.stock_names_box.delete("1.0", "end")
            self.stock_names_box.insert("end", stock_summary())
            self.stock_names_box.configure(state="disabled")

    def tick(self):
        if hasattr(self, "sub_label"):
            self.refresh_info()
        self.after(3000, self.tick)

    def generate(self):
        remain = COOLDOWN - (now_ts() - self.last_gen)
        if remain > 0:
            self.status.configure(text=f"Asteapta {remain}s pana poti genera iar.", text_color="#ffbd59"); return
        product = self.current_product()
        path = os.path.join(STOCK_DIR, f"{product}.txt")
        if not os.path.exists(path) or stock_count(product) <= 0:
            self.status.configure(text="Nu exista stock pentru produsul asta ❌", text_color="#ff6868"); return
        with open(path, "r", encoding="utf-8") as f:
            lines = [x.strip() for x in f.readlines() if x.strip()]
        item, remaining = lines[0], lines[1:]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(remaining))
        self.out.delete("1.0", "end"); self.out.insert("end", item)
        if pyperclip:
            try: pyperclip.copy(item)
            except Exception: pass
        stats = load_json(STATS_FILE, {"generated_total": 0})
        stats["generated_total"] = stats.get("generated_total", 0) + 1
        save_json(STATS_FILE, stats)
        users = load_json(USERS_FILE, {})
        if self.current_user in users:
            users[self.current_user]["generated"] = users[self.current_user].get("generated", 0) + 1
            save_json(USERS_FILE, users)
        self.last_gen = now_ts()
        self.status.configure(text="A fost copiat in clipboard ✅", text_color="#65d887")
        with open(os.path.join(OUTPUT_DIR, "last_generated.txt"), "w", encoding="utf-8") as f:
            f.write(item)
        self.refresh_info()

if __name__ == "__main__":
    App().mainloop()
