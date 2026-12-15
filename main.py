import sqlite3
import tkinter as tk
from datetime import date, datetime, timedelta
from tkinter import messagebox, ttk

# ---------- Database ----------
db = sqlite3.connect("fittrack.db")  # created next to this script
db.execute("PRAGMA foreign_keys = ON")
db.executescript("""
CREATE TABLE IF NOT EXISTS members(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL, age INTEGER NOT NULL,
    plan TEXT NOT NULL, joined TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS workouts(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    exercise TEXT NOT NULL, sets INTEGER, reps INTEGER, weight REAL, day TEXT);
CREATE TABLE IF NOT EXISTS progress(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
    weight REAL, goal TEXT, day TEXT);
""")


def q(sql, args=()):
    return db.execute(sql, args).fetchall()


def run(sql, args=()):
    db.execute(sql, args)
    db.commit()


if not q("SELECT 1 FROM members LIMIT 1"):  # first launch: sample data
    for n, a, p in [("Rahul", 18, "Monthly"), ("Arjun", 20, "Yearly"), ("Kiran", 19, "Monthly")]:
        run("INSERT INTO members(name, age, plan, joined) VALUES (?,?,?,?)", (n, a, p, str(date.today())))
    for i, ex in enumerate(["Bench Press", "Squats", "Deadlift", "Squats", "Bench Press"]):
        d = date.today() - timedelta(days=i * 31)
        run("INSERT INTO workouts(member_id, exercise, sets, reps, weight, day) VALUES (?,?,?,?,?,?)",
            (1 + i % 3, ex, 4, 8, 40 + i * 5, str(d)))

# ---------- Theme ----------
try:
    from PIL import Image, ImageDraw, ImageFilter, ImageTk
except ImportError:
    raise SystemExit("Pillow is missing. In the terminal run:  pip install pillow")

try:  # crisp text on Windows high-DPI screens
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

BG, FIELD, INK = "#070A12", "#151B2A", "#0D1220"
WHITE, GRAY = "#FFFFFF", "#8B93A7"
FONT = "Segoe UI"
CARD, LINE, LIME = (14, 19, 32, 215), (46, 56, 78, 255), (182, 242, 58, 255)


def F(size, bold=False):  # pixel-based fonts keep the layout identical on every screen
    return (FONT, -round(size * 1.34), "bold" if bold else "normal")


root = tk.Tk()
root.title("FitTrack - Gym Management")
sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
root.geometry(f"{int(sw * 0.92)}x{int(sh * 0.88)}+{int(sw * 0.04)}+{int(sh * 0.03)}")
root.minsize(980, 620)
cv = tk.Canvas(root, bg=BG, highlightthickness=0)
cv.pack(fill="both", expand=True)
bg_item = cv.create_image(0, 0, anchor="nw", tags="bg")

st = ttk.Style()
st.theme_use("clam")
st.configure("Treeview", background=INK, fieldbackground=INK, foreground=WHITE,
             rowheight=40, borderwidth=0, font=F(11))
st.configure("Treeview.Heading", background=INK, foreground=GRAY, borderwidth=0,
             font=F(10), relief="flat")
st.map("Treeview", background=[("selected", "#232B3D")], foreground=[("selected", WHITE)])
st.map("Treeview.Heading", background=[("active", INK)])
st.configure("TCombobox", fieldbackground=FIELD, background=FIELD, foreground=WHITE,
             arrowcolor=WHITE, bordercolor=FIELD, lightcolor=FIELD, darkcolor=FIELD, padding=4)
st.map("TCombobox", fieldbackground=[("readonly", FIELD)], foreground=[("readonly", WHITE)],
       selectbackground=[("readonly", FIELD)], selectforeground=[("readonly", WHITE)])
root.option_add("*TCombobox*Listbox.background", FIELD)
root.option_add("*TCombobox*Listbox.foreground", WHITE)
root.option_add("*TCombobox*Listbox.font", F(11))


# ---------- Background + glass drawing ----------
_bg_cache = {}


def make_bg(W, H):
    """Dark navy with soft green glow along a diagonal and a faint dot pattern."""
    if (W, H) in _bg_cache:
        return _bg_cache[(W, H)]
    w, h = max(W // 4, 1), max(H // 4, 1)
    img = Image.new("RGB", (w, h), (7, 10, 18))
    d = ImageDraw.Draw(img)
    for cx, cy, rx, ry, col in [(0.72, 0.08, 0.30, 0.12, (30, 60, 12)), (0.45, 0.38, 0.30, 0.12, (24, 50, 12)),
                                (0.15, 0.70, 0.28, 0.12, (18, 40, 12)), (0.92, 0.85, 0.22, 0.12, (14, 28, 64))]:
        d.ellipse((w * (cx - rx), h * (cy - ry), w * (cx + rx), h * (cy + ry)), fill=col)
    img = img.filter(ImageFilter.GaussianBlur(radius=w * 0.05)).resize((W, H), Image.BILINEAR)
    d = ImageDraw.Draw(img)
    for x in range(16, W, 28):
        for y in range(16, H, 28):
            d.rectangle((x, y, x + 1, y + 1), fill=(44, 54, 70))
    _bg_cache.clear()
    _bg_cache[(W, H)] = img
    return img


shapes, buttons, live = [], [], []
S = {"page": "Home", "layout": None}


def glass(x, y, w, h, r=20, fill=CARD, line=LINE):
    if w > 2 and h > 2:
        shapes.append((int(x), int(y), int(w), int(h), min(r, int(h) // 2, int(w) // 2), fill, line))


def render(W, H):
    base = make_bg(W, H).convert("RGBA")
    k = 2  # draw at 2x then shrink, for smooth edges
    layer = Image.new("RGBA", (W * k, H * k), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for x, y, w, h, r, fill, line in shapes:
        d.rounded_rectangle((x * k, y * k, (x + w) * k, (y + h) * k), radius=r * k,
                            fill=fill, outline=line, width=k)
    layer = layer.resize((W, H), Image.LANCZOS)
    render.photo = ImageTk.PhotoImage(Image.alpha_composite(base, layer))
    cv.itemconfigure(bg_item, image=render.photo)


def T(x, y, text, size=11, color=WHITE, bold=False, anchor="nw"):
    cv.create_text(int(x), int(y), text=text, fill=color, anchor=anchor, font=F(size, bold), tags="dyn")


def btn(x, y, w, h, text, cmd, primary=True):
    if primary:
        glass(x, y, w, h, h // 2, LIME, LIME)
    else:
        glass(x, y, w, h, h // 2, (14, 19, 32, 200), (70, 84, 112, 255))
    T(x + w / 2, y + h / 2, text, 11, "#0A1200" if primary else WHITE, True, "center")
    buttons.append((x, y, w, h, cmd))


def fld(x, y, w, h=40):
    glass(x, y, w, h, 14, (21, 27, 42, 255), LINE)


def host(widget):
    live.append(widget)
    return cv.create_window(0, 0, window=widget, anchor="nw", tags="ui")


def put(win, x, y, w, h):
    cv.coords(win, int(x), int(y))
    cv.itemconfigure(win, width=int(max(w, 20)), height=int(max(h, 20)))


def E():
    return tk.Entry(cv, font=F(11), bg=FIELD, fg=WHITE, relief="flat", bd=0,
                    insertbackground=WHITE, highlightthickness=0)


def C(values):
    c = ttk.Combobox(cv, values=values, state="readonly", font=F(11))
    if values:
        c.set(values[0])
    return c


def mk_table(cols, widths):
    t = ttk.Treeview(cv, columns=cols, show="headings")
    for c, w in zip(cols, widths):
        t.heading(c, text=c, anchor="w")
        t.column(c, width=w, anchor="w")
    return t


def member_options():
    return [f"{i} · {n}" for i, n in q("SELECT id, name FROM members ORDER BY id")]


def member_id(choice):
    return int(choice.split(" · ")[0])


def need_members():
    if not member_options():
        messagebox.showinfo("No members yet", "Add a member first, then come back.")
        return True
    return False


# ---------- Header, navigation, layout engine ----------
NAV = ["Home", "Members", "Workouts", "Progress"]


def header(W):
    glass(32, 24, 46, 46, 14, (255, 255, 255, 255), (255, 255, 255, 255))
    T(55, 47, "FT", 13, "#0A0F1A", True, "center")
    T(90, 24, "FitTrack", 16, WHITE, True)
    T(90, 48, "Gym Management", 10, GRAY)
    glass(330, 22, 452, 52, 26, (16, 22, 36, 230), LINE)
    for i, n in enumerate(NAV):
        bx = 338 + i * 108
        if n == S["page"]:
            glass(bx, 28, 104, 40, 20, (255, 255, 255, 255), (255, 255, 255, 255))
        T(bx + 52, 48, n, 11, "#0A0F1A" if n == S["page"] else GRAY, n == S["page"], "center")
        buttons.append((bx, 28, 104, 40, lambda n=n: show(n)))


def relayout(*_):
    W, H = cv.winfo_width(), cv.winfo_height()
    if W < 100 or not S["layout"]:
        return
    shapes.clear()
    buttons.clear()
    cv.delete("dyn")
    header(W)
    S["layout"](W, H)
    render(W, H)
    cv.tag_lower("bg")


def show(name):
    for w in live:
        w.destroy()
    live.clear()
    cv.delete("ui")
    S["page"], S["layout"] = name, pages[name]()
    relayout()


_job = [None]


def on_cfg(_):
    if _job[0]:
        root.after_cancel(_job[0])
    _job[0] = root.after(80, relayout)


def on_click(e):
    for x, y, w, h, cmd in reversed(buttons):
        if x <= e.x <= x + w and y <= e.y <= y + h:
            return cmd()


def on_move(e):
    hit = any(x <= e.x <= x + w and y <= e.y <= y + h for x, y, w, h, _ in buttons)
    cv.config(cursor="hand2" if hit else "")


cv.bind("<Configure>", on_cfg)
cv.bind("<Button-1>", on_click)
cv.bind("<Motion>", on_move)


# ---------- Home ----------
def page_home():
    used, CAP = q("SELECT COUNT(*) FROM members")[0][0], 50
    avg_age = q("SELECT AVG(age) FROM members")[0][0] or 0
    stats = [("Members", used, "Total registered"),
             ("Workouts", q("SELECT COUNT(*) FROM workouts")[0][0], "Logged so far"),
             ("Average age", f"{avg_age:.0f}", "Across all members"),
             ("Yearly plans", q("SELECT COUNT(*) FROM members WHERE plan='Yearly'")[0][0], "Active")]
    months, d = [], date.today().replace(day=1)
    for _ in range(6):
        months.append(d)
        d = (d - timedelta(days=1)).replace(day=1)
    months.reverse()
    counts = [q("SELECT COUNT(*) FROM workouts WHERE strftime('%Y-%m', day)=?",
                (m.strftime("%Y-%m"),))[0][0] for m in months]
    tbl = mk_table(("ID", "Name", "Age", "Plan", "Joined"), (70, 220, 80, 120, 140))
    for r in q("SELECT id, name, age, plan, joined FROM members ORDER BY id DESC LIMIT 8"):
        tbl.insert("", "end", values=r)
    tw = host(tbl)

    def layout(W, H):
        T(32, 104, "Manage your\nFitness business", 26, WHITE, True)
        T(32, 188, datetime.now().strftime("%d %b %Y, %I:%M%p"), 11, GRAY)
        btn(32, 222, 300, 44, "+  New member", lambda: show("Members"))
        btn(32, 274, 300, 44, "Log workout", lambda: show("Workouts"), False)
        glass(32, 336, 300, 214)
        T(52, 352, "Gym capacity", 14, WHITE, True)
        T(52, 378, f"{used} of {CAP} member spots used", 10, GRAY)
        for i in range(CAP):
            x, y = 62 + (i % 10) * 24, 424 + (i // 10) * 22
            col = WHITE if i < used else "#2E3547"
            cv.create_oval(x - 4, y - 4, x + 4, y + 4, fill=col, outline=col, tags="dyn")
        T(52, 520, f"{min(used * 100 // CAP, 100)}% full", 12, WHITE, True)

        rx, rw = 364, W - 364 - 32
        cw = (rw - 36) / 4
        for i, (t, v, sub) in enumerate(stats):
            x = rx + i * (cw + 12)
            glass(x, 104, cw, 108, 18)
            T(x + 18, 118, t, 11, GRAY)
            T(x + 18, 140, str(v), 24, WHITE, True)
            T(x + 18, 182, sub, 10, GRAY)
        glass(rx, 228, rw, 200)
        T(rx + 20, 242, "Workout activity", 14, WHITE, True)
        slot, top = rw / 6, max(max(counts), 1)
        bw = min(34, slot * 0.4)
        for i, (m, n) in enumerate(zip(months, counts)):
            bh = bw + (116 - bw) * n / top
            bx, by = rx + slot * i + slot / 2 - bw / 2, 396 - bh
            col = (255, 255, 255, 255) if n == max(counts) and n else (52, 62, 86, 255)
            glass(bx, by, bw, bh, bw // 2, col, col)
            if n:
                T(bx + bw / 2, by - 6, str(n), 10, GRAY, False, "s")
            T(bx + bw / 2, 404, m.strftime("%b"), 10, GRAY, False, "n")
        T(rx, 444, "Recent members", 14, WHITE, True)
        glass(rx, 474, rw, H - 474 - 24)
        put(tw, rx + 14, 482, rw - 28, H - 474 - 24 - 16)

    return layout


# ---------- Shared layout for form pages ----------
def make_page(title, fields, btn_text, cmd, tbl, tools=None):
    wins = [(host(w), lab, wd, isinstance(w, ttk.Combobox)) for lab, w, wd in fields]
    tw = host(tbl)
    sw_ = host(tools[0]) if tools else None

    def layout(W, H):
        T(32, 100, title, 22, WHITE, True)
        glass(32, 146, W - 64, 108)
        x = 52
        for win, lab, wd, is_c in wins:
            T(x, 160, lab, 10, GRAY)
            fld(x, 182, wd)
            put(win, x + (4 if is_c else 12), 186 if is_c else 188, wd - (8 if is_c else 24), 32 if is_c else 28)
            x += wd + 16
        btn(x + 4, 182, 150, 40, btn_text, cmd)
        top = 272
        if tools:
            fld(32, 272, 330)
            put(sw_, 44, 278, 306, 28)
            btn(W - 32 - 170, 272, 170, 40, "Delete selected", tools[1], False)
            top = 330
        glass(32, top, W - 64, H - top - 24)
        put(tw, 46, top + 8, W - 92, H - top - 24 - 16)

    return layout


# ---------- Members ----------
def page_members():
    name_e, age_e, search_e = E(), E(), E()
    plan_c = C(["Monthly", "Quarterly", "Yearly"])
    sv = tk.StringVar()
    search_e.config(textvariable=sv)
    tbl = mk_table(("ID", "Name", "Age", "Plan", "Joined"), (80, 260, 90, 140, 160))

    def refresh(*_):
        tbl.delete(*tbl.get_children())
        s = f"%{sv.get().strip()}%"
        for r in q("SELECT id, name, age, plan, joined FROM members "
                   "WHERE name LIKE ? OR plan LIKE ? ORDER BY id", (s, s)):
            tbl.insert("", "end", values=r)

    def add_member():
        name, age = name_e.get().strip(), age_e.get().strip()
        if not name or not age:
            return messagebox.showerror("Missing details", "Enter the member's name and age.")
        if not age.isdigit() or not 1 <= int(age) <= 100:
            return messagebox.showerror("Invalid age", "Age must be a number between 1 and 100.")
        run("INSERT INTO members(name, age, plan, joined) VALUES (?,?,?,?)",
            (name, int(age), plan_c.get(), str(date.today())))
        name_e.delete(0, "end")
        age_e.delete(0, "end")
        refresh()

    def delete_member():
        sel = tbl.selection()
        if not sel:
            return messagebox.showinfo("Select a member", "Click a member in the table first.")
        mid, name = tbl.item(sel[0])["values"][:2]
        if messagebox.askyesno("Delete member", f"Delete {name} and all their workouts and progress?"):
            run("DELETE FROM members WHERE id=?", (mid,))
            refresh()

    sv.trace_add("write", refresh)
    refresh()
    return make_page("All members", [("Name", name_e, 260), ("Age", age_e, 100), ("Plan", plan_c, 170)],
                     "Add member", add_member, tbl, (search_e, delete_member))


# ---------- Workouts ----------
def page_workouts():
    mem_c = C(member_options())
    ex_c = C(["Bench Press", "Squats", "Lat Pulldown", "Deadlift", "Shoulder Press", "Bicep Curl"])
    sets_e, reps_e, wt_e = E(), E(), E()
    tbl = mk_table(("Date", "Member", "Exercise", "Sets", "Reps", "Weight (kg)"), (120, 180, 200, 80, 80, 130))

    def refresh():
        tbl.delete(*tbl.get_children())
        for r in q("SELECT w.day, m.name, w.exercise, w.sets, w.reps, w.weight FROM workouts w "
                   "JOIN members m ON m.id = w.member_id ORDER BY w.day DESC, w.id DESC LIMIT 100"):
            tbl.insert("", "end", values=r)

    def save():
        if need_members():
            return
        try:
            s, r, w = int(sets_e.get()), int(reps_e.get()), float(wt_e.get())
            if s <= 0 or r <= 0 or w < 0:
                raise ValueError
        except ValueError:
            return messagebox.showerror("Invalid workout", "Sets and reps must be positive numbers, and weight can't be negative.")
        run("INSERT INTO workouts(member_id, exercise, sets, reps, weight, day) VALUES (?,?,?,?,?,?)",
            (member_id(mem_c.get()), ex_c.get(), s, r, w, str(date.today())))
        for e in (sets_e, reps_e, wt_e):
            e.delete(0, "end")
        refresh()

    refresh()
    return make_page("Workout tracker", [("Member", mem_c, 190), ("Exercise", ex_c, 180), ("Sets", sets_e, 70),
                                         ("Reps", reps_e, 70), ("Weight (kg)", wt_e, 110)],
                     "Save workout", save, tbl)


# ---------- Progress ----------
def page_progress():
    mem_c = C(member_options())
    wt_e = E()
    goal_c = C(["Muscle Gain", "Weight Loss", "Strength", "Fitness"])
    tbl = mk_table(("Date", "Member", "Weight (kg)", "Goal"), (130, 200, 150, 180))

    def refresh():
        tbl.delete(*tbl.get_children())
        for r in q("SELECT p.day, m.name, p.weight, p.goal FROM progress p "
                   "JOIN members m ON m.id = p.member_id ORDER BY p.day DESC, p.id DESC LIMIT 100"):
            tbl.insert("", "end", values=r)

    def save():
        if need_members():
            return
        try:
            w = float(wt_e.get())
            if not 0 < w <= 400:
                raise ValueError
        except ValueError:
            return messagebox.showerror("Invalid weight", "Enter a weight between 1 and 400 kg.")
        run("INSERT INTO progress(member_id, weight, goal, day) VALUES (?,?,?,?)",
            (member_id(mem_c.get()), w, goal_c.get(), str(date.today())))
        wt_e.delete(0, "end")
        refresh()

    refresh()
    return make_page("Fitness progress", [("Member", mem_c, 190), ("Weight (kg)", wt_e, 140), ("Goal", goal_c, 180)],
                     "Save progress", save, tbl)


pages = {"Home": page_home, "Members": page_members, "Workouts": page_workouts, "Progress": page_progress}
show("Home")
root.mainloop()
