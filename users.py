# users.py
# المستخدمين والصلاحيات وسجل العمليات

import ui
import storage
from files_extra import add_log, backup_data
from validation import check_text

ROLES = {"owner": "صاحب المحل", "manager": "المدير", "cashier": "الكاشير"}

CASHIER_SCREENS = ["الرئيسية", "بيع جديد", "الفواتير", "المعلقة", "العملاء", "المنتجات", "الحجوزات", "الوردية"]
MANAGER_SCREENS = CASHIER_SCREENS + ["المشتريات", "المصروفات", "التقارير", "السجل"]
PERMISSIONS = {"cashier": CASHIER_SCREENS, "manager": MANAGER_SCREENS,
               "owner": MANAGER_SCREENS + ["المستخدمين"]}


def login(db, username, password):
    """يرجع المستخدم لو البيانات صح، أو None"""
    for user in db["users"]:
        if user["username"] == username.strip().lower() and user["password"] == password:
            return user
    return None


def add_user(db, username, password, role):
    username = username.strip().lower()
    error = check_text(username, "اسم المستخدم")
    if error:
        return error
    if len(password) < 4:
        return "كلمة المرور 4 حروف على الأقل"
    for user in db["users"]:
        if user["username"] == username:
            return "الاسم مستخدم قبل كده"
    db["users"].append({"username": username, "password": password, "role": role})
    storage.save(db, "users")
    return ""


def show_users(app, page):
    db = app["db"]
    ui.title(page, "المستخدمين والصلاحيات")
    bar = ui.toolbar(page)
    rows = []
    for u in db["users"]:
        screens = "، ".join(PERMISSIONS.get(u["role"], []))
        rows.append((u["username"], [u["username"], ROLES.get(u["role"], u["role"]), screens]))
    tree = ui.table(page, ["المستخدم", "النوع", "الشاشات المسموحة"], rows)
    tree.column("c2", width=650)

    def add():
        def save(values):
            role = "cashier"
            for key, name in ROLES.items():
                if name == values["role"]:
                    role = key
            error = add_user(db, values["username"], values["password"], role)
            if not error:
                add_log(db, app["user"]["username"], "إضافة مستخدم", values["username"])
                app["refresh"]()
            return error

        ui.form("مستخدم جديد", [("username", "اسم المستخدم (إنجليزي)", ""), ("password", "كلمة المرور", ""),
                                ("role", "النوع", ROLES["cashier"], list(ROLES.values()))], save)

    def delete():
        name = ui.selected(tree)
        if not name:
            return
        if name == app["user"]["username"]:
            ui.show_result("مينفعش تحذف حسابك وأنت داخل بيه")
        elif ui.confirm():
            for user in db["users"]:
                if user["username"] == name:
                    db["users"].remove(user)
                    break
            storage.save(db, "users")
            add_log(db, app["user"]["username"], "حذف مستخدم", name)
            app["refresh"]()

    def backup():
        path = backup_data()
        ui.show_result("", "النسخة الاحتياطية:\n" + path)

    ui.button(bar, "+ مستخدم", add).pack(side="right", padx=4)
    ui.button(bar, "حذف", delete, ui.RED).pack(side="right", padx=4)
    ui.button(bar, "نسخة احتياطية", backup, ui.NAVY).pack(side="left", padx=4)


def show_log(app, page):
    ui.title(page, "سجل العمليات")
    rows = []
    number = 0
    for r in reversed(app["db"]["log"]):
        rows.append((str(number), [r["user"], r["action"], r["date"], r["details"]]))
        number += 1
    tree = ui.table(page, ["الموظف", "العملية", "التاريخ", "التفاصيل"], rows, height=18)
    tree.column("c2", width=160)
    tree.column("c3", width=420)
