# customers.py
# العملاء والحسابات الآجلة وتحصيل الديون

import ui
import storage
from files_extra import add_log, add_money
from validation import to_number, check_text, check_phone


def find_customer(db, customer_id):
    for customer in db["customers"]:
        if customer["customer_id"] == customer_id:
            return customer
    return None


def customer_name(db, customer_id):
    customer = find_customer(db, customer_id)
    if customer:
        return customer["name"]
    return "عميل نقدي"


def balance(db, customer_id):
    """المتبقي على العميل = الآجل - اللي سدده - المرتجع المخصوم"""
    credit = 0
    my_invoices = []    # أرقام فواتير العميل
    for invoice in db["invoices"]:
        if invoice["customer_id"] == customer_id:
            credit += invoice["total"] - invoice["paid"]
            my_invoices.append(invoice["sale_id"])
    paid = 0
    for payment in db["payments"]:
        if payment["customer_id"] == customer_id:
            paid += payment["amount"]
    returned = 0
    for item in db["returns"]:
        if item["sale_id"] in my_invoices:
            returned += item["from_debt"]
    return round(credit - paid - returned, 2)


def total_debts(db):
    """مجموع اللي على كل العملاء."""
    total = 0
    for customer in db["customers"]:
        total += balance(db, customer["customer_id"])
    return total


def add_customer(db, values):
    error = check_text(values["name"], "اسم العميل") or check_phone(values["phone"])
    if error:
        return error
    for customer in db["customers"]:
        if customer["phone"] == values["phone"]:
            return "رقم الهاتف مسجل لعميل تاني"
    limit, error = to_number(values["credit_limit"], "حد الآجل")
    if error:
        return error
    db["customers"].append({"customer_id": storage.next_id(db["customers"], "customer_id", "C"),
                            "name": values["name"], "phone": values["phone"],
                            "address": values["address"], "credit_limit": limit})
    storage.save(db, "customers")
    return ""


def collect(db, customer_id, amount, method, user):
    if amount <= 0 or amount > balance(db, customer_id):
        return f"المبلغ لازم يكون بين 0 و {balance(db, customer_id):.2f}"
    db["payments"].append({"payment_id": storage.next_id(db["payments"], "payment_id", "D"),
                           "date": storage.now(), "customer_id": customer_id, "amount": amount,
                           "method": method, "user": user})
    storage.save(db, "payments")
    add_money(db, "تحصيل دين", amount, method, user, customer_id)
    add_log(db, user, "تحصيل دين", f"{customer_name(db, customer_id)}: {amount:.2f}")
    return ""


def add_window(app, after):
    def save(values):
        error = add_customer(app["db"], values)
        if not error:
            after()
        return error

    # الكاشير مايقدرش يحدد حد آجل غير الافتراضي
    fields = [("name", "اسم العميل", ""), ("phone", "رقم الهاتف", ""), ("address", "العنوان", "")]
    def save_cashier(values):
        values["credit_limit"] = 5000
        return save(values)

    if app["user"]["role"] == "cashier":
        ui.form("إضافة عميل", fields, save_cashier)
    else:
        ui.form("إضافة عميل", fields + [("credit_limit", "حد الآجل", "5000")], save)


def history_text(db, customer_id):
    customer = find_customer(db, customer_id)
    bought = []
    bought_total = 0
    for invoice in db["invoices"]:
        if invoice["customer_id"] == customer_id:
            bought.append(invoice)
            bought_total += invoice["total"]
    text = [f"{customer['name']} - {customer['phone']}",
            f"إجمالي المشتريات: {bought_total:.2f}",
            f"المتبقي: {balance(db, customer_id):.2f}", "", "--- الفواتير ---"]
    for i in bought:
        text.append(f"{i['sale_id']} | {i['date'][:10]} | {i['total']:.2f} | دفع {i['paid']:.2f}")
    text.append("\n--- المدفوعات ---")
    for p in db["payments"]:
        if p["customer_id"] == customer_id:
            text.append(f"{p['date'][:10]} | {p['amount']:.2f} | {p['method']} | {p['user']}")
    return "\n".join(text)


def show_customers(app, page):
    db = app["db"]
    ui.title(page, "العملاء والحسابات الآجلة")
    total = total_debts(db)
    ui.cards(page, [("إجمالي المبالغ المستحقة", f"{total:.2f} ج.م", ui.RED),
                    ("عدد العملاء", len(db["customers"]), ui.TEAL)], 2)
    bar = ui.toolbar(page)
    search = ui.tk.Entry(bar, font=ui.FONT, width=28, justify="right")
    search.pack(side="right", padx=6)
    ui.tk.Label(bar, text="بحث:", bg=ui.BG, font=ui.BOLD).pack(side="right")

    def rows():
        result = []
        for c in db["customers"]:
            if search.get().strip().lower() in f"{c['customer_id']} {c['name']} {c['phone']}".lower():
                result.append((c["customer_id"], [c["customer_id"], c["name"], c["phone"],
                                                  f"{balance(db, c['customer_id']):.2f}",
                                                  f"{c['credit_limit']:.0f}"]))
        return result

    tree = ui.table(page, ["الرقم", "الاسم", "الهاتف", "المتبقي", "حد الآجل"], rows(), height=9)
    def on_search(event):
        ui.fill(tree, rows())

    search.bind("<KeyRelease>", on_search)

    def pay():
        customer_id = ui.selected(tree)
        if not customer_id:
            return

        def save(values):
            amount, error = to_number(values["amount"], "المبلغ", 0.01)
            error = error or collect(db, customer_id, amount, values["method"], app["user"]["username"])
            if not error:
                app["refresh"]()
            return error

        ui.form(f"تحصيل من {customer_name(db, customer_id)} (عليه {balance(db, customer_id):.2f})",
                [("amount", "المبلغ المدفوع", ""), ("method", "طريقة الدفع", "نقدي", ["نقدي", "بطاقة", "تحويل"])],
                save, "تأكيد الدفع")

    def details():
        customer_id = ui.selected(tree)
        if customer_id:
            ui.text_window("ملف العميل", history_text(db, customer_id))

    def new_customer():
        add_window(app, app["refresh"])

    ui.button(bar, "+ إضافة عميل", new_customer).pack(side="left", padx=4)
    ui.button(bar, "تحصيل مبلغ (F7)", pay, ui.GREEN).pack(side="left", padx=4)
    ui.button(bar, "ملف العميل", details, ui.NAVY).pack(side="left", padx=4)
