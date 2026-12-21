# bookings.py
# الحجوزات والعربون

import ui
import storage
import customers
from files_extra import add_log, add_money
from validation import to_number, to_whole, check_text, check_phone

WAITING = "في انتظار المنتج"
ARRIVED = "المنتج وصل"
READY = "جاهز للاستلام"
DONE = "تم الاستلام"
CANCELLED = "ملغي"


def find_booking(db, booking_id):
    for booking in db["bookings"]:
        if booking["booking_id"] == booking_id:
            return booking
    return None


def add_booking(db, values, user):
    error = check_text(values["customer"], "اسم العميل") or check_phone(values["phone"])
    if error:
        return error
    product_id = values["product"].split(" - ")[0]
    if product_id not in db["products"]:
        return "اختار المنتج"
    quantity, error = to_whole(values["quantity"], "الكمية", 1)
    if error:
        return error
    total = round(db["products"][product_id]["price"] * quantity, 2)
    deposit, error = to_number(values["deposit"], "العربون")
    if error:
        return error
    if deposit > total:
        return f"العربون أكبر من السعر الكامل ({total:.2f})"
    booking_id = storage.next_id(db["bookings"], "booking_id", "B")
    db["bookings"].append({"booking_id": booking_id, "date": storage.now(), "customer": values["customer"],
                           "phone": values["phone"], "product_id": product_id, "quantity": quantity,
                           "total": total, "deposit": deposit, "expected": values["expected"],
                           "status": WAITING, "notes": values["notes"]})
    storage.save(db, "bookings")
    add_money(db, "عربون", deposit, "نقدي", user, booking_id)
    add_log(db, user, "حجز جديد", booking_id)
    return ""


def change_status(db, booking_id, status, user):
    booking = find_booking(db, booking_id)
    if booking["status"] in [DONE, CANCELLED]:
        return "الحجز مقفول"
    booking["status"] = status
    storage.save(db, "bookings")
    if status == CANCELLED:    # نرجع العربون
        add_money(db, "رد عربون", -booking["deposit"], "نقدي", user, booking_id)
    add_log(db, user, "حالة حجز " + booking_id, status)
    return ""


def pick_up(db, booking_id, method, user):
    """تحصيل المتبقي وعمل الفاتورة النهائية."""
    booking = find_booking(db, booking_id)
    if booking["status"] != READY:
        return "لازم الحجز يكون (جاهز للاستلام) الأول"
    product = db["products"].get(booking["product_id"])
    if not product or product["stock"] < booking["quantity"]:
        return "الكمية مش موجودة في المخزون"
    sale_id = storage.next_id(db["invoices"], "sale_id", "S")
    date = storage.now()
    total = booking["total"]
    db["invoices"].append({"sale_id": sale_id, "date": date, "user": user, "customer_id": "",
                           "subtotal": total, "discount": 0.0, "total": total, "paid": total})
    db["sales"].append({"sale_id": sale_id, "date": date, "product_id": product["product_id"],
                        "product_name": product["name"], "quantity": booking["quantity"],
                        "unit_price": round(total / booking["quantity"], 2), "line_total": total,
                        "discount": 0.0, "cost": product["cost"]})
    product["stock"] -= booking["quantity"]
    booking["status"] = DONE
    storage.save(db, "invoices")
    storage.save(db, "sales")
    storage.save(db, "products")
    storage.save(db, "bookings")
    add_money(db, "باقي حجز", total - booking["deposit"], method, user, sale_id)
    add_log(db, user, "استلام حجز", f"{booking_id} -> {sale_id}")
    return ""


def show_bookings(app, page):
    db, user = app["db"], app["user"]["username"]
    ui.title(page, "الحجوزات والعربون")
    bar = ui.toolbar(page)
    search = ui.tk.Entry(bar, font=ui.FONT, width=18, justify="right")
    search.pack(side="right", padx=6)
    ui.tk.Label(bar, text="بحث:", bg=ui.BG, font=ui.BOLD).pack(side="right")

    def rows():
        result = []
        for b in reversed(db["bookings"]):
            name = db["products"].get(b["product_id"], {}).get("name", b["product_id"])
            values = [b["booking_id"], b["customer"], b["phone"], name, b["quantity"], f"{b['total']:.2f}",
                      f"{b['deposit']:.2f}", f"{b['total'] - b['deposit']:.2f}", b["status"]]
            if search.get().strip().lower() in f"{b['booking_id']} {b['customer']} {b['phone']}".lower():
                result.append((b["booking_id"], values))
        return result

    tree = ui.table(page, ["الرقم", "العميل", "الهاتف", "المنتج", "الكمية", "الإجمالي", "العربون",
                           "المتبقي", "الحالة"], rows())
    tree.column("c3", width=180)
    tree.column("c8", width=130)
    def on_search(event):
        ui.fill(tree, rows())

    search.bind("<KeyRelease>", on_search)

    def done(error):
        if ui.show_result(error):
            app["refresh"]()

    def new():
        choices = []
        for p in db["products"].values():
            choices.append(f"{p['product_id']} - {p['name']} - {p['price']:.0f}")
        if not choices:
            ui.show_result("مفيش منتجات")
            return

        def save(values):
            error = add_booking(db, values, user)
            if not error:
                app["refresh"]()
            return error

        ui.form("حجز جديد", [("customer", "اسم العميل", ""), ("phone", "رقم الهاتف", ""),
                             ("product", "المنتج", choices[0], choices), ("quantity", "الكمية", "1"),
                             ("deposit", "العربون", "0"), ("expected", "موعد الوصول المتوقع", ""),
                             ("notes", "ملاحظات", "")], save)

    def status(new_status):
        booking_id = ui.selected(tree)
        if booking_id and (new_status != CANCELLED or ui.confirm()):
            done(change_status(db, booking_id, new_status, user))

    def receive():
        booking_id = ui.selected(tree)
        if not booking_id:
            return

        def save(values):
            error = pick_up(db, booking_id, values["method"], user)
            if not error:
                ui.show_result("", "تم الاستلام وعمل الفاتورة النهائية")
                app["refresh"]()
            return error

        booking = find_booking(db, booking_id)
        ui.form(f"المتبقي {booking['total'] - booking['deposit']:.2f}",
                [("method", "طريقة الدفع", "نقدي", ["نقدي", "بطاقة", "تحويل"])], save, "تحصيل واستلام")

    def mark_arrived():
        status(ARRIVED)

    def mark_ready():
        status(READY)

    def cancel():
        status(CANCELLED)

    ui.button(bar, "+ حجز جديد", new).pack(side="left", padx=3)
    ui.button(bar, "وصل", mark_arrived, ui.NAVY).pack(side="left", padx=3)
    ui.button(bar, "جاهز", mark_ready, ui.AMBER).pack(side="left", padx=3)
    ui.button(bar, "تحصيل واستلام", receive, ui.GREEN).pack(side="left", padx=3)
    ui.button(bar, "إلغاء الحجز", cancel, ui.RED).pack(side="left", padx=3)
