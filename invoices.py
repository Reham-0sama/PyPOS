# invoices.py
# الفواتير والفواتير المعلقة والمرتجعات

import ui
import storage
import sales
import customers
from files_extra import add_log, add_money
from validation import to_whole, check_text


def returned_quantity(db, sale_id, product_id):
    total = 0
    for item in db["returns"]:
        if item["sale_id"] == sale_id and item["product_id"] == product_id:
            total += item["quantity"]
    return total


def find_invoice(db, sale_id):
    for invoice in db["invoices"]:
        if invoice["sale_id"] == sale_id:
            return invoice
    return None


def sale_lines(db, sale_id):
    """المنتجات اللي في فاتورة معينة."""
    lines = []
    for line in db["sales"]:
        if line["sale_id"] == sale_id:
            lines.append(line)
    return lines


def make_return(db, sale_id, product_id, quantity, reason, restock, user):
    """يرجع (المبلغ اللي يرجع للعميل كاش, "") أو (0, الخطأ)
    الفاتورة الأصلية مبتتمسحش، بنعمل عملية مرتجع مرتبطة بيها."""
    line = None
    for item in sale_lines(db, sale_id):
        if item["product_id"] == product_id:
            line = item
    if not line:
        return 0, "المنتج مش في الفاتورة دي"
    available = line["quantity"] - returned_quantity(db, sale_id, product_id)
    if quantity <= 0 or quantity > available:
        return 0, f"أقصى كمية ترجع: {available}"
    amount = round(line["line_total"] / line["quantity"] * quantity, 2)

    # لو العميل عليه دين من الفاتورة، المرتجع يتخصم من الدين الأول
    invoice = find_invoice(db, sale_id)
    from_debt = 0.0
    if invoice["customer_id"]:
        from_debt = round(min(amount, max(customers.balance(db, invoice["customer_id"]), 0)), 2)
    cash_back = round(amount - from_debt, 2)

    db["returns"].append({"return_id": storage.next_id(db["returns"], "return_id", "R"), "date": storage.now(),
                          "sale_id": sale_id, "product_id": product_id, "quantity": quantity, "amount": amount,
                          "cost": line["cost"], "from_debt": from_debt, "reason": reason, "user": user})
    storage.save(db, "returns")
    if restock and product_id in db["products"]:    # صالح للبيع يرجع المخزون
        db["products"][product_id]["stock"] += quantity
        storage.save(db, "products")
    add_money(db, "مرتجع", -cash_back, "نقدي", user, sale_id)
    add_log(db, user, "مرتجع", f"{sale_id} - {product_id} x {quantity}")
    return cash_back, ""


def invoice_status(db, invoice):
    for item in db["returns"]:
        if item["sale_id"] == invoice["sale_id"]:
            return "فيها مرتجع"
    if invoice["paid"] < invoice["total"]:
        return "آجلة"
    return "مدفوعة"


def show_invoices(app, page):
    db = app["db"]
    ui.title(page, "الفواتير")
    bar = ui.toolbar(page)
    search = ui.tk.Entry(bar, font=ui.FONT, width=30, justify="right")
    search.pack(side="right", padx=6)
    ui.tk.Label(bar, text="بحث (رقم / عميل / تاريخ):", bg=ui.BG, font=ui.BOLD).pack(side="right")

    def rows():
        result = []
        for i in reversed(db["invoices"]):
            values = [i["sale_id"], customers.customer_name(db, i["customer_id"]), i["date"], i["user"],
                      f"{i['total']:.2f}", f"{i['paid']:.2f}", invoice_status(db, i)]
            if search.get().strip().lower() in " ".join(values).lower():
                result.append((i["sale_id"], values))
        return result

    tree = ui.table(page, ["الرقم", "العميل", "التاريخ", "الموظف", "الإجمالي", "المدفوع وقت البيع", "الحالة"], rows())
    tree.column("c2", width=160)
    def on_search(event):
        ui.fill(tree, rows())

    search.bind("<KeyRelease>", on_search)

    def receipt():
        sale_id = ui.selected(tree)
        if sale_id:
            sales.show_receipt(sale_id)

    def give_back():
        sale_id = ui.selected(tree)
        if not sale_id:
            return
        choices = []
        for line in sale_lines(db, sale_id):
            choices.append(f"{line['product_id']} - {line['product_name']}")

        def save(values):
            quantity, error = to_whole(values["quantity"], "الكمية", 1)
            error = error or check_text(values["reason"], "سبب المرتجع")
            if error:
                return error
            if not ui.confirm():
                return ""
            cash_back, error = make_return(db, sale_id, values["product"].split(" - ")[0], quantity,
                                           values["reason"], values["restock"] == "نعم", app["user"]["username"])
            if not error:
                ui.show_result("", f"رجّع للعميل {cash_back:.2f} ج.م")
                app["refresh"]()
            return error

        ui.form("مرتجع " + sale_id, [("product", "المنتج", choices[0], choices), ("quantity", "الكمية", "1"),
                                     ("reason", "السبب", ""), ("restock", "صالح للبيع؟", "نعم", ["نعم", "لا"])], save)

    ui.button(bar, "عرض / طباعة الإيصال", receipt).pack(side="left", padx=4)
    if app["user"]["role"] != "cashier":
        ui.button(bar, "مرتجع (F8)", give_back, ui.AMBER).pack(side="left", padx=4)


def show_held(app, page):
    db = app["db"]
    ui.title(page, "الفواتير المعلقة")
    bar = ui.toolbar(page)
    rows = []
    for h in db["held"]:
        values = [h["hold_id"], customers.customer_name(db, h["customer_id"]), h["date"], h["user"],
                  len(h["items"].split("|"))]
        rows.append((h["hold_id"], values))
    tree = ui.table(page, ["الرقم", "العميل", "وقت التعليق", "الموظف", "عدد المنتجات"], rows)

    def resume():
        hold_id = ui.selected(tree)
        if not hold_id:
            return
        if app["cart"]:
            ui.show_result("خلص أو علق الفاتورة الحالية الأول")
            return
        app["customer"], problems = sales.resume_sale(db, app["cart"], hold_id)
        app["go"]("بيع جديد")
        if problems:
            ui.show_result(problems)

    def delete():
        hold_id = ui.selected(tree)
        if hold_id and ui.confirm():
            for held in db["held"]:
                if held["hold_id"] == hold_id:
                    db["held"].remove(held)
                    break
            storage.save(db, "held")
            add_log(db, app["user"]["username"], "إلغاء فاتورة معلقة", hold_id)
            app["refresh"]()

    ui.button(bar, "استكمال الفاتورة", resume, ui.GREEN).pack(side="right", padx=4)
    ui.button(bar, "إلغاء", delete, ui.RED).pack(side="right", padx=4)
