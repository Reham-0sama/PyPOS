# sales.py
# شاشة البيع: السلة والإجمالي والدفع

import ui
import storage
import products
import customers
from files_extra import add_log, add_money, receipt_text, save_receipt
from validation import to_number, to_whole

CASHIER_MAX_DISCOUNT = 5    # أقصى خصم للكاشير (%)


# ---------- الحسابات ----------

def quantity_in_cart(cart, product_id):
    total = 0
    for item in cart:
        if item["id"] == product_id:
            total += item["qty"]
    return total


def add_to_cart(db, cart, product_id, quantity=1):
    product = db["products"].get(product_id)
    if not product:
        return "المنتج غير موجود"
    in_cart = quantity_in_cart(cart, product_id)
    if quantity <= 0:
        return "الكمية لازم تكون أكبر من صفر"
    if in_cart + quantity > product["stock"]:
        return f"الكمية المتاحة {product['stock'] - in_cart} بس"
    for item in cart:
        if item["id"] == product_id:
            item["qty"] += quantity
            update_line(item)
            return ""
    item = {"id": product_id, "name": product["name"], "price": product["price"], "qty": quantity, "discount": 0.0}
    update_line(item)
    cart.append(item)
    return ""


def update_line(item):
    item["line_total"] = round(item["price"] * item["qty"] - item["discount"], 2)


def set_quantity(db, cart, product_id, quantity):
    for item in cart:
        if item["id"] == product_id:
            if quantity <= 0:
                cart.remove(item)
            elif quantity > db["products"][product_id]["stock"]:
                return f"الكمية المتاحة {db['products'][product_id]['stock']} بس"
            else:
                item["qty"] = quantity
                item["discount"] = min(item["discount"], item["price"] * quantity)
                update_line(item)
    return ""


def set_discount(cart, product_id, amount, role):
    for item in cart:
        if item["id"] == product_id:
            full = item["price"] * item["qty"]
            if amount > full:
                return "الخصم أكبر من سعر السطر"
            if role == "cashier" and amount > full * CASHIER_MAX_DISCOUNT / 100:
                return f"الكاشير أقصى خصم له {CASHIER_MAX_DISCOUNT}%"
            item["discount"] = amount
            update_line(item)
    return ""


def cart_totals(cart):
    """يرجع (قبل الخصم, الخصم, النهائي)"""
    subtotal = 0
    discount = 0
    for item in cart:
        subtotal += item["price"] * item["qty"]
        discount += item["discount"]
    return round(subtotal, 2), round(discount, 2), round(subtotal - discount, 2)


def complete_sale(db, cart, customer_id, payments, user):
    """payments = {"نقدي": .., "بطاقة": .., "تحويل": ..}
    يرجع (رقم الفاتورة, الباقي للعميل, "") أو ("", 0, الخطأ)"""
    if not cart:
        return "", 0, "السلة فاضية"
    # نتأكد من المخزون تاني قبل الحفظ
    for item in cart:
        product = db["products"].get(item["id"])
        if not product or item["qty"] > product["stock"]:
            return "", 0, f"الكمية غير متاحة: {item['name']}"
    subtotal, discount, total = cart_totals(cart)
    received = round(sum(payments.values()), 2)
    change = round(max(received - total, 0), 2)
    if change > payments.get("نقدي", 0):
        return "", 0, "البطاقة والتحويل مينفعش يزيدوا عن الإجمالي"
    paid = round(received - change, 2)
    remaining = round(total - paid, 2)
    if remaining > 0:    # بيع آجل
        if not customer_id:
            return "", 0, "المبلغ غير كافي (البيع الآجل محتاج عميل مسجل)"
        customer = customers.find_customer(db, customer_id)
        if customers.balance(db, customer_id) + remaining > customer["credit_limit"]:
            return "", 0, f"العميل هيعدي حد الآجل ({customer['credit_limit']:.0f})"

    sale_id = storage.next_id(db["invoices"], "sale_id", "S")
    date = storage.now()
    invoice = {"sale_id": sale_id, "date": date, "user": user, "customer_id": customer_id,
               "subtotal": subtotal, "discount": discount, "total": total, "paid": paid}
    db["invoices"].append(invoice)
    lines = []
    for item in cart:
        product = db["products"][item["id"]]
        product["stock"] -= item["qty"]    # المخزون ينقص تلقائياً
        lines.append({"sale_id": sale_id, "date": date, "product_id": item["id"],
                      "product_name": item["name"], "quantity": item["qty"], "unit_price": item["price"],
                      "line_total": item["line_total"], "discount": item["discount"], "cost": product["cost"]})
    db["sales"].extend(lines)
    storage.save(db, "invoices")
    storage.save(db, "sales")
    storage.save(db, "products")

    real = dict(payments)
    real["نقدي"] = round(real.get("نقدي", 0) - change, 2)
    for method, amount in real.items():
        add_money(db, "بيع", amount, method, user, sale_id)

    name = customers.customer_name(db, customer_id)
    save_receipt(receipt_text(invoice, lines, name, real), sale_id)
    add_log(db, user, "بيع", f"{sale_id} بمبلغ {total:.2f}")
    return sale_id, change, ""


def hold_sale(db, cart, customer_id, user):
    if not cart:
        return "السلة فاضية"
    parts = []
    for i in cart:
        parts.append(f"{i['id']}:{i['qty']}:{i['discount']}")
    items = "|".join(parts)
    hold_id = storage.next_id(db["held"], "hold_id", "H")
    db["held"].append({"hold_id": hold_id, "date": storage.now(), "user": user,
                       "customer_id": customer_id, "items": items})
    storage.save(db, "held")
    return ""


def resume_sale(db, cart, hold_id):
    """يرجع الفاتورة المعلقة للسلة. يرجع (العميل, تنبيهات)"""
    for held in db["held"]:
        if held["hold_id"] == hold_id:
            cart.clear()
            problems = []
            for part in held["items"].split("|"):
                product_id, quantity, discount = part.split(":")
                error = add_to_cart(db, cart, product_id, int(quantity))
                if error:
                    problems.append(f"{product_id}: {error}")
                else:
                    set_discount(cart, product_id, float(discount), "owner")
            db["held"].remove(held)
            storage.save(db, "held")
            return held["customer_id"], "\n".join(problems)
    return "", "الفاتورة غير موجودة"


# ---------- الشاشة ----------

def show_sale(app, page):
    db, cart = app["db"], app["cart"]
    ui.title(page, "بيع جديد")
    body = ui.tk.Frame(page, bg=ui.BG)
    body.pack(fill="both", expand=True)
    right = ui.tk.Frame(body, bg=ui.BG)    # المنتجات
    left = ui.tk.Frame(body, bg=ui.BG)     # الفاتورة
    body.columnconfigure(0, weight=1, uniform="half")
    body.columnconfigure(1, weight=1, uniform="half")
    body.rowconfigure(0, weight=1)
    left.grid(row=0, column=0, sticky="nsew")
    right.grid(row=0, column=1, sticky="nsew")

    search = ui.tk.Entry(right, font=ui.BIG, justify="right")
    search.pack(fill="x", padx=16, pady=4)
    ui.tk.Label(right, text="اكتب الاسم أو الباركود واضغط Enter", bg=ui.BG, fg=ui.GRAY).pack()

    def found_rows():
        rows = []
        for p in products.search_products(db, search.get()):
            rows.append((p["product_id"], [p["name"], f"{p['price']:.2f}", p["stock"], p["product_id"]]))
        return rows

    found = ui.table(right, ["المنتج", "السعر", "المتاح", "الرقم"], found_rows())
    found.column("c0", width=230)

    customer_label = ui.tk.Label(left, font=ui.BOLD, bg=ui.BG, fg=ui.NAVY)
    customer_label.pack(anchor="e", padx=16)
    top = ui.toolbar(left)
    basket = ui.table(left, ["المنتج", "السعر", "الكمية", "الخصم", "الإجمالي"], [], height=8)
    basket.column("c0", width=200)
    total_label = ui.tk.Label(left, font=ui.BIG, bg=ui.WHITE, fg=ui.TEAL, pady=8)
    total_label.pack(fill="x", padx=16)

    def redraw(keep=""):
        rows = []
        for i in cart:
            values = [i["name"], f"{i['price']:.2f}", i["qty"], f"{i['discount']:.2f}", f"{i['line_total']:.2f}"]
            rows.append((i["id"], values))
        ui.fill(basket, rows)
        if keep and basket.exists(keep):
            basket.selection_set(keep)
        subtotal, discount, total = cart_totals(cart)
        total_label.config(text=f"الإجمالي: {total:.2f} ج.م\nقبل الخصم {subtotal:.2f}  |  الخصم {discount:.2f}")
        customer_label.config(text="العميل: " + customers.customer_name(db, app["customer"]))

    def add(product_id):
        error = add_to_cart(db, cart, product_id)
        if error:
            ui.show_result(error)
        redraw(product_id)

    def enter(event):
        # قارئ الباركود بيكتب الرقم ويدوس Enter لوحده
        product = products.find_by_code(db, search.get())
        matches = products.search_products(db, search.get())
        if not search.get().strip():
            return
        if product:
            add(product["product_id"])
        elif matches:
            add(matches[0]["product_id"])
        else:
            ui.show_result("المنتج غير موجود")
            return
        search.delete(0, "end")
        ui.fill(found, found_rows())

    search.bind("<Return>", enter)
    def on_type(event):
        if event.keysym != "Return":
            ui.fill(found, found_rows())

    def on_double_click(event):
        if found.selection():
            add(found.selection()[0])

    search.bind("<KeyRelease>", on_type)
    found.bind("<Double-1>", on_double_click)

    def step(amount):
        product_id = ui.selected(basket)
        if not product_id:
            return
        current = quantity_in_cart(cart, product_id)
        error = set_quantity(db, cart, product_id, current + amount)
        if error:
            ui.show_result(error)
        redraw(product_id)

    def remove():
        product_id = ui.selected(basket)
        if product_id and ui.confirm("حذف المنتج من الفاتورة؟"):
            set_quantity(db, cart, product_id, 0)
            redraw()

    def edit_value(label, key):
        product_id = ui.selected(basket)
        if not product_id:
            return

        def save(values):
            if key == "qty":
                number, error = to_whole(values["value"], label, 1)
                if not error:
                    error = set_quantity(db, cart, product_id, number)
            else:
                number, error = to_number(values["value"], label)
                if not error:
                    error = set_discount(cart, product_id, number, app["user"]["role"])
            redraw(product_id)
            return error

        ui.form(label, [("value", label, "")], save)

    def plus():
        step(1)

    def minus():
        step(-1)

    def change_quantity():
        edit_value("الكمية", "qty")

    def change_discount():
        edit_value("الخصم بالجنيه", "discount")

    for text, command in [("+", plus), ("-", minus), ("الكمية", change_quantity),
                          ("خصم", change_discount), ("حذف", remove)]:
        ui.button(top, text, command, ui.NAVY).pack(side="right", padx=2)

    def choose_customer(event=None):
        names = ["عميل نقدي"]
        for c in db["customers"]:
            names.append(f"{c['customer_id']} - {c['name']} - {c['phone']}")

        def save(values):
            choice = values["customer"]
            if choice == "عميل نقدي":
                app["customer"] = ""
            else:
                app["customer"] = choice.split(" - ")[0]
            redraw()
            return ""

        ui.form("اختيار عميل", [("customer", "العميل", names[0], names)], save, "اختيار")

    ui.button(top, "عميل (F3)", choose_customer, ui.GRAY).pack(side="left", padx=2)
    def new_customer():
        customers.add_window(app, redraw)

    ui.button(top, "+ عميل", new_customer, ui.GRAY).pack(side="left", padx=2)

    def hold(event=None):
        if ui.show_result(hold_sale(db, cart, app["customer"], app["user"]["username"]), "تم تعليق الفاتورة"):
            cart.clear()
            app["customer"] = ""
            redraw()

    def cancel():
        if cart and ui.confirm("إلغاء الفاتورة الحالية؟"):
            cart.clear()
            app["customer"] = ""
            redraw()

    def pay(event=None):
        if not cart:
            ui.show_result("السلة فاضية")
            return
        pay_window(app, redraw)

    actions = ui.toolbar(left)
    ui.button(actions, "الدفع (F9)", pay, ui.GREEN).pack(side="right", padx=4, expand=True, fill="x")
    ui.button(actions, "تعليق (F5)", hold, ui.AMBER).pack(side="right", padx=4)
    ui.button(actions, "إلغاء", cancel, ui.RED).pack(side="right", padx=4)

    app["keys"].update({"F2": search.focus_set, "F3": choose_customer, "F5": hold, "F9": pay,
                        "plus": plus, "minus": minus, "Delete": remove})
    search.focus_set()
    redraw()


def pay_window(app, redraw):
    db, cart = app["db"], app["cart"]
    total = cart_totals(cart)[2]
    win = ui.window("الدفع")
    ui.tk.Label(win, text=f"إجمالي الفاتورة: {total:.2f} ج.م", font=ui.BIG, bg=ui.BG,
                fg=ui.NAVY).grid(row=0, column=0, columnspan=2, padx=20, pady=10)
    entries = {}
    for row, method in enumerate(["نقدي", "بطاقة", "تحويل"], start=1):
        ui.tk.Label(win, text=method, font=ui.BOLD, bg=ui.BG).grid(row=row, column=1, padx=10, pady=4)
        entries[method] = ui.tk.Entry(win, font=ui.BIG, width=12, justify="center")
        entries[method].grid(row=row, column=0, padx=10, pady=4)
    entries["نقدي"].insert(0, f"{total:.2f}")
    entries["نقدي"].focus_set()
    entries["نقدي"].select_range(0, "end")
    status = ui.tk.Label(win, font=ui.BOLD, bg=ui.BG)
    status.grid(row=4, column=0, columnspan=2)

    def read():
        payments = {}
        for method, entry in entries.items():
            value, error = to_number(entry.get() or "0", method)
            if error:
                return None, error
            payments[method] = value
        return payments, ""

    def update(event=None):
        payments, error = read()
        if error:
            status.config(text=error, fg=ui.RED)
            return
        difference = round(total - sum(payments.values()), 2)
        if difference > 0:
            status.config(text=f"المتبقي: {difference:.2f}", fg=ui.RED)
        else:
            status.config(text=f"الباقي للعميل: {abs(difference):.2f}", fg=ui.GREEN)

    def finish(event=None):
        payments, error = read()
        change = 0
        sale_id = ""
        if not error:
            sale_id, change, error = complete_sale(db, cart, app["customer"], payments, app["user"]["username"])
        if error:
            ui.messagebox.showerror("خطأ", error, parent=win)
            return
        win.destroy()
        cart.clear()
        app["customer"] = ""
        app["refresh"]()
        show_receipt(sale_id)
        ui.messagebox.showinfo("تمت عملية البيع بنجاح", f"فاتورة {sale_id}\nالباقي للعميل: {change:.2f} ج.م")

    for entry in entries.values():
        entry.bind("<KeyRelease>", update)
    win.bind("<Return>", finish)
    win.bind("<F10>", finish)
    ui.button(win, "إتمام البيع (F10)", finish, ui.GREEN).grid(row=5, column=0, columnspan=2, pady=12)
    update()


def show_receipt(sale_id):
    import os
    path = os.path.join(os.path.dirname(storage.DATA_DIR), "receipts", f"receipt_{sale_id}.txt")
    try:
        with open(path, encoding="utf-8-sig") as file:
            ui.text_window("الإيصال " + sale_id, file.read())
    except FileNotFoundError:
        ui.show_result("ملف الإيصال غير موجود")
