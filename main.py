# main.py
# بداية البرنامج: تسجيل الدخول والقائمة الجانبية
# للتشغيل: افتح الملف ده ودوس Run

import ui
import storage
import users
import sales
import products
import customers
import bookings
import purchases
import invoices
import money
import reports
from files_extra import backup_data

# اسم الشاشة -> الدالة اللي بترسمها
SCREENS = {
    "الرئيسية": reports.show_dashboard,
    "بيع جديد": sales.show_sale,
    "الفواتير": invoices.show_invoices,
    "المعلقة": invoices.show_held,
    "العملاء": customers.show_customers,
    "المنتجات": products.show_products,
    "الحجوزات": bookings.show_bookings,
    "المشتريات": purchases.show_purchases,
    "المصروفات": money.show_expenses,
    "الوردية": money.show_shift,
    "التقارير": reports.show_reports,
    "المستخدمين": users.show_users,
    "السجل": users.show_log,
}

# اختصارات بتفتح شاشة
SHORTCUTS = {"F1": "بيع جديد", "F4": "المعلقة", "F6": "الحجوزات", "F7": "العملاء", "F8": "الفواتير"}


def clear(widget):
    for child in widget.winfo_children():
        child.destroy()


def show_login(app):
    root = app["root"]
    clear(root)
    app["user"] = None
    box = ui.tk.Frame(root, bg=ui.WHITE, padx=50, pady=40)
    box.place(relx=0.5, rely=0.5, anchor="center")
    ui.tk.Label(box, text="PyPOS", font=("Segoe UI", 34, "bold"), bg=ui.WHITE, fg=ui.NAVY).pack()
    ui.tk.Label(box, text="محل الإلكترونيات", font=ui.BOLD, bg=ui.WHITE, fg=ui.TEAL).pack(pady=(0, 16))
    entries = []
    for label, hide in [("اسم المستخدم", ""), ("كلمة المرور", "*")]:
        ui.tk.Label(box, text=label, bg=ui.WHITE, font=ui.FONT).pack()
        entry = ui.tk.Entry(box, font=ui.FONT, justify="center", show=hide, width=26)
        entry.pack(pady=4)
        entries.append(entry)

    def enter(event=None):
        user = users.login(app["db"], entries[0].get(), entries[1].get())
        if user:
            app["user"] = user
            show_main(app)
        else:
            ui.show_result("اسم المستخدم أو كلمة المرور غلط")

    for entry in entries:
        entry.bind("<Return>", enter)
    ui.button(box, "تسجيل الدخول", enter).pack(fill="x", pady=14)
    ui.tk.Label(box, text="JOE INDUSTRIES", bg=ui.WHITE, fg=ui.GRAY).pack()
    entries[0].focus_set()


def menu_button(app, side, name):
    """زرار واحد في القائمة الجانبية."""
    def open_screen():
        app["go"](name)

    item = ui.tk.Button(side, text=name, command=open_screen, bg=ui.NAVY, fg=ui.WHITE, font=ui.BOLD,
                        relief="flat", anchor="e", padx=16, pady=3, cursor="hand2")
    item.pack(fill="x")
    return item


def show_main(app):
    root = app["root"]
    clear(root)
    user = app["user"]
    allowed = users.PERMISSIONS.get(user["role"], users.CASHIER_SCREENS)

    footer = ui.tk.Label(root, text="PyPOS  •  JOE INDUSTRIES", bg=ui.NAVY, fg=ui.WHITE, pady=3)
    footer.pack(side="bottom", fill="x")
    side = ui.tk.Frame(root, bg=ui.NAVY, width=170)
    side.pack(side="right", fill="y")
    page = ui.tk.Frame(root, bg=ui.BG)
    page.pack(side="right", fill="both", expand=True)

    def go(name):
        if name not in allowed:
            ui.show_result("مالكش صلاحية للشاشة دي")
            return
        app["screen"] = name
        app["keys"] = {}    # اختصارات الشاشة الحالية
        clear(page)
        SCREENS[name](app, page)
        for screen, item in menu.items():
            if screen == name:
                item.config(bg=ui.TEAL)
            else:
                item.config(bg=ui.NAVY)

    def refresh():
        go(app["screen"])

    app["go"] = go
    app["refresh"] = refresh

    ui.tk.Label(side, text="PyPOS", font=ui.BIG, bg=ui.NAVY, fg=ui.AMBER).pack(pady=10, padx=40)
    menu = {}
    for name in SCREENS:
        if name in allowed:
            menu[name] = menu_button(app, side, name)

    def logout():
        show_login(app)

    ui.button(side, "تسجيل الخروج", logout, ui.RED).pack(side="bottom", fill="x", padx=8, pady=8)
    ui.tk.Label(side, text=f"{user['username']} - {users.ROLES.get(user['role'], '')}",
                bg=ui.NAVY, fg=ui.WHITE).pack(side="bottom")
    go("الرئيسية")


def on_key(app, event):
    """اختصارات لوحة المفاتيح"""
    if not app["user"] or event.widget.winfo_toplevel() != app["root"]:
        return
    key = event.keysym
    if key == "KP_Add":    # + و - اللي في لوحة الأرقام
        key = "plus"
    if key == "KP_Subtract":
        key = "minus"
    # + و - و Delete متتنفذش وإحنا بنكتب في خانة
    if key in ["plus", "minus", "Delete"] and event.widget.winfo_class() == "Entry":
        return
    if key in app["keys"]:
        app["keys"][key]()
    elif key in SHORTCUTS:
        app["go"](SHORTCUTS[key])
    elif key == "Escape":
        app["go"]("الرئيسية")


def main():
    root = ui.tk.Tk()
    root.title("PyPOS - Electronics Store")
    root.geometry("1280x720")
    root.configure(bg=ui.BG)
    try:
        root.state("zoomed")    # ملء الشاشة على ويندوز
    except ui.tk.TclError:
        pass
    ui.setup_style()

    app = {"root": root, "db": storage.load_all(), "user": None, "cart": [], "customer": "",
           "keys": {}, "screen": "", "go": None, "refresh": None}
    def key_pressed(event):
        on_key(app, event)

    root.bind_all("<Key>", key_pressed)

    def close():
        backup_data()    # نسخة احتياطية تلقائية
        root.destroy()

    root.protocol("WM_DELETE_WINDOW", close)
    show_login(app)
    root.mainloop()


if __name__ == "__main__":
    main()
