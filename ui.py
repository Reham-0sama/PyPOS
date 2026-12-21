# ui.py
# شكل البرنامج: الألوان والأزرار والجداول والنوافذ
# ألوان العرض (Phase 1): تيل وأمبر وكريم ومنت — نفس هوية بريزنتيشن المشروع

import tkinter as tk
from tkinter import ttk, messagebox

# لو عايزين نغير الألوان نغيرها من هنا بس
DARK = "#0F3D3E"
NAVY = DARK          # نفس اللون القديم بالاسم القديم، عشان باقي الملفات ما تتغيرش
TEAL = "#1F7A72"
AMBER = "#F2A33A"
RED = "#B3261E"
GREEN = "#1F7A72"
GRAY = "#5C6B6A"
BG = "#E8F3F1"
WHITE = "#FFFFFF"
CREAM = "#FCE9CC"
MINT = "#E3F1EF"
INK = "#1B2B2B"
FONT = ("Segoe UI", 11)
BOLD = ("Segoe UI", 11, "bold")
BIG = ("Segoe UI", 18, "bold")


def setup_style():
    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Treeview", font=FONT, rowheight=28, background=WHITE, fieldbackground=WHITE)
    style.configure("Treeview.Heading", font=BOLD, background=DARK, foreground=WHITE)
    style.map("Treeview", background=[("selected", TEAL)], foreground=[("selected", WHITE)])


def button(parent, text, command, color=TEAL):
    return tk.Button(parent, text=text, command=command, bg=color, fg=WHITE, font=BOLD,
                     relief="flat", padx=14, pady=6, cursor="hand2",
                     activebackground=DARK, activeforeground=WHITE)


def title(parent, text):
    tk.Label(parent, text=text, font=BIG, bg=BG, fg=DARK).pack(anchor="e", padx=16, pady=(12, 6))


def toolbar(parent):
    bar = tk.Frame(parent, bg=BG)
    bar.pack(fill="x", padx=16, pady=4)
    return bar


def cards(parent, items, columns=4):
    """items = قائمة من (العنوان, القيمة, اللون)"""
    box = tk.Frame(parent, bg=BG)
    box.pack(fill="x", padx=10)
    for i, (label, value, color) in enumerate(items):
        card = tk.Frame(box, bg=WHITE, highlightbackground=color, highlightthickness=2)
        # العمود معكوس عشان أول كارت يبقى على اليمين
        card.grid(row=i // columns, column=columns - 1 - i % columns, padx=6, pady=6, sticky="nsew")
        tk.Label(card, text=label, font=FONT, bg=WHITE, fg=GRAY).pack(pady=(8, 0), padx=10)
        tk.Label(card, text=value, font=BIG, bg=WHITE, fg=color).pack(pady=(0, 8), padx=10)
    for column in range(columns):
        box.columnconfigure(column, weight=1, uniform="card")


def table(parent, headings, rows, height=12):
    """rows = قائمة من (المفتاح, [القيم]). أول عمود بيظهر على اليمين."""
    frame = tk.Frame(parent, bg=BG)
    frame.pack(fill="both", expand=True, padx=16, pady=6)
    columns = []
    for i in range(len(headings)):
        columns.append(f"c{i}")
    shown = list(reversed(columns))    # عشان العربي يبدأ من اليمين
    tree = ttk.Treeview(frame, columns=columns, show="headings", height=height,
                        displaycolumns=shown, selectmode="browse")
    for i in range(len(headings)):
        column = columns[i]
        tree.heading(column, text=headings[i])
        tree.column(column, anchor="center", width=90, minwidth=60)
    scroll = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=scroll.set)
    scroll.pack(side="left", fill="y")
    tree.pack(side="right", fill="both", expand=True)
    fill(tree, rows)
    return tree


def fill(tree, rows):
    for item in tree.get_children():
        tree.delete(item)
    for key, values in rows:
        tree.insert("", "end", iid=key, values=values)


def selected(tree):
    """المفتاح بتاع الصف المختار، أو "" لو مفيش."""
    choice = tree.selection()
    if not choice:
        messagebox.showwarning("تنبيه", "اختار صف من الجدول الأول")
        return ""
    return choice[0]


def show_result(error, success="تم حفظ العملية بنجاح"):
    """يعرض رسالة خطأ أو نجاح. يرجع True لو نجحت."""
    if error:
        messagebox.showerror("خطأ", error)
        return False
    messagebox.showinfo("تم", success)
    return True


def confirm(question="هل أنت متأكد من تنفيذ هذه العملية؟"):
    return messagebox.askyesno("تأكيد", question)


def window(title_text):
    win = tk.Toplevel(bg=BG)
    win.title(title_text)
    def close(event):
        win.destroy()

    win.bind("<Escape>", close)
    win.grab_set()
    win.focus_force()
    return win


def form(title_text, fields, on_save, save_text="حفظ"):
    """نافذة إدخال.
    fields = قائمة من (المفتاح, العنوان, القيمة الافتراضية, [اختيارات اختياري])
    on_save تاخد قاموس القيم وترجع رسالة خطأ أو "" """
    win = window(title_text)
    entries = {}
    for row, field in enumerate(fields):
        key, label, default = field[0], field[1], field[2]
        tk.Label(win, text=label, font=FONT, bg=BG).grid(row=row, column=1, sticky="e", padx=10, pady=4)
        if len(field) > 3:
            widget = ttk.Combobox(win, values=field[3], state="readonly", font=FONT, width=28, justify="right")
            widget.set(default)
        else:
            widget = tk.Entry(win, font=FONT, width=30, justify="right")
            widget.insert(0, default)
        widget.grid(row=row, column=0, padx=10, pady=4)
        entries[key] = widget

    def submit(event=None):
        values = {}
        for key, widget in entries.items():
            values[key] = widget.get().strip()
        error = on_save(values)
        if error:
            messagebox.showerror("خطأ", error, parent=win)
        elif win.winfo_exists():
            win.destroy()

    button(win, save_text, submit).grid(row=len(fields), column=0, columnspan=2, pady=12)
    win.bind("<Return>", submit)
    if fields:
        first_key = fields[0][0]
        entries[first_key].focus_set()
    return win


def text_window(title_text, text):
    win = window(title_text)
    box = tk.Text(win, font=("Consolas", 11), width=44, height=28)
    box.tag_configure("right", justify="right")
    box.insert("1.0", text, "right")
    box.configure(state="disabled")
    box.pack(padx=10, pady=10)
    button(win, "إغلاق", win.destroy, GRAY).pack(pady=(0, 10))
