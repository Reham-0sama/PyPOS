# purchases.py
# الموردين والمشتريات

import ui
import storage
from files_extra import add_log, add_money
from validation import to_number, to_whole, check_text, check_phone


def supplier_balance(db, supplier_id):
    """الفلوس اللي علينا للمورد."""
    total = 0
    for p in db["purchases"]:
        if p["supplier_id"] == supplier_id:
            total += p["total"] - p["paid"]
    return round(total, 2)


def add_supplier(db, values):
    error = check_text(values["name"], "اسم المورد") or check_phone(values["phone"])
    if error:
        return error
    db["suppliers"].append({"supplier_id": storage.next_id(db["suppliers"], "supplier_id", "V"),
                            "name": values["name"], "phone": values["phone"], "address": values["address"]})
    storage.save(db, "suppliers")
    return ""


def add_row(db, supplier_id, product_id, quantity, cost, total, paid, user):
    db["purchases"].append({"purchase_id": storage.next_id(db["purchases"], "purchase_id", "M"),
                            "date": storage.now(), "supplier_id": supplier_id, "product_id": product_id,
                            "quantity": quantity, "cost": cost, "total": total, "paid": paid, "user": user})
    storage.save(db, "purchases")


def buy(db, supplier_id, product_id, quantity, cost, paid, user):
    total = round(quantity * cost, 2)
    if paid > total:
        return f"المدفوع أكبر من الإجمالي ({total:.2f})"
    add_row(db, supplier_id, product_id, quantity, cost, total, paid, user)
    product = db["products"][product_id]
    product["stock"] += quantity    # المخزون يزيد تلقائياً
    product["cost"] = cost
    storage.save(db, "products")
    add_money(db, "شراء", -paid, "نقدي", user, supplier_id)
    add_log(db, user, "شراء بضاعة", f"{product['name']} x {quantity}")
    return ""


def pay_supplier(db, supplier_id, amount, user):
    if amount > supplier_balance(db, supplier_id):
        return "المبلغ أكبر من المستحق للمورد"
    add_row(db, supplier_id, "", 0, 0.0, 0.0, amount, user)    # سطر سداد
    add_money(db, "سداد مورد", -amount, "نقدي", user, supplier_id)
    add_log(db, user, "سداد مورد", f"{supplier_id}: {amount:.2f}")
    return ""


def show_purchases(app, page):
    db, user = app["db"], app["user"]["username"]
    ui.title(page, "الموردين والمشتريات")
    bar = ui.toolbar(page)
    rows = []
    for s in db["suppliers"]:
        bought = 0
        for p in db["purchases"]:
            if p["supplier_id"] == s["supplier_id"]:
                bought += p["total"]
        rows.append((s["supplier_id"], [s["supplier_id"], s["name"], s["phone"], f"{bought:.2f}",
                                        f"{supplier_balance(db, s['supplier_id']):.2f}"]))
    tree = ui.table(page, ["الرقم", "المورد", "الهاتف", "إجمالي المشتريات", "المتبقي له"], rows)

    def finish(error):
        if not error:
            app["refresh"]()
        return error

    def new_supplier():
        def save(values):
            return finish(add_supplier(db, values))

        ui.form("مورد جديد", [("name", "الاسم", ""), ("phone", "الهاتف", ""), ("address", "العنوان", "")], save)

    def new_purchase():
        supplier_id = ui.selected(tree)
        choices = []
        for p in db["products"].values():
            choices.append(f"{p['product_id']} - {p['name']}")
        if not supplier_id or not choices:
            return

        def save(values):
            quantity, error = to_whole(values["quantity"], "الكمية", 1)
            if error:
                return error
            cost, error = to_number(values["cost"], "سعر الشراء", 0.01)
            if error:
                return error
            paid, error = to_number(values["paid"], "المدفوع")
            if error:
                return error
            return finish(buy(db, supplier_id, values["product"].split(" - ")[0], quantity, cost, paid, user))

        ui.form("شراء جديد", [("product", "المنتج", choices[0], choices), ("quantity", "الكمية", "1"),
                              ("cost", "سعر الشراء للقطعة", ""), ("paid", "المدفوع", "0")], save)

    def pay():
        supplier_id = ui.selected(tree)
        if not supplier_id:
            return

        def save(values):
            amount, error = to_number(values["amount"], "المبلغ", 0.01)
            if error:
                return error
            return finish(pay_supplier(db, supplier_id, amount, user))

        ui.form(f"المستحق: {supplier_balance(db, supplier_id):.2f}", [("amount", "المبلغ", "")], save, "سداد")

    ui.button(bar, "+ مورد", new_supplier).pack(side="right", padx=4)
    ui.button(bar, "+ شراء جديد", new_purchase, ui.NAVY).pack(side="right", padx=4)
    ui.button(bar, "سداد للمورد", pay, ui.GREEN).pack(side="right", padx=4)
