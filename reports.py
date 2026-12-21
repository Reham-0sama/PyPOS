# reports.py
# لوحة التحكم والتقارير

import os
import csv
import ui
import storage
import customers
import purchases


def add_up(rows, column, start=""):
    """مجموع عمود في جدول من تاريخ معين (فاضي = الكل)"""
    total = 0
    for row in rows:
        if row["date"][:10] >= start:
            total += row[column]
    return total


def total_sales(db, start=""):
    """صافي المبيعات = المبيعات - المرتجعات"""
    return round(add_up(db["invoices"], "total", start) - add_up(db["returns"], "amount", start), 2)


def count_rows(rows, start=""):
    count = 0
    for row in rows:
        if row["date"][:10] >= start:
            count += 1
    return count


def count_sales(db, start=""):
    return count_rows(db["invoices"], start)


def quantities_sold(db, start=""):
    """قاموس: اسم المنتج -> الكمية المبيعة"""
    totals = {}
    names = {}
    for line in db["sales"]:
        names[line["product_id"]] = line["product_name"]
        if line["date"][:10] >= start:
            totals[line["product_id"]] = totals.get(line["product_id"], 0) + line["quantity"]
    for back in db["returns"]:
        if back["date"][:10] >= start and back["product_id"] in totals:
            totals[back["product_id"]] -= back["quantity"]
    result = {}
    for key, value in totals.items():
        result[names[key]] = value
    return result


def best_seller(db, start=""):
    best_name = "لا يوجد"
    best_quantity = 0
    for name, quantity in quantities_sold(db, start).items():
        if quantity > best_quantity:
            best_name = name
            best_quantity = quantity
    return best_name


def low_stock(db):
    result = []
    for p in db["products"].values():
        if p["stock"] <= p["min_stock"]:
            result.append(p)
    return result


def profit(db, start=""):
    """الربح = (سعر البيع - سعر الشراء) - المرتجعات - المصروفات"""
    gain = 0
    for line in db["sales"]:
        if line["date"][:10] >= start:
            gain += line["line_total"] - line["cost"] * line["quantity"]
    back = 0
    for item in db["returns"]:
        if item["date"][:10] >= start:
            back += item["amount"] - item["cost"] * item["quantity"]
    return round(gain - back - add_up(db["expenses"], "amount", start), 2)


def report_rows(db, start=""):
    """كل أرقام التقرير كقائمة (البيان, القيمة)"""
    bought = []    # فواتير المشتريات (من غير سطور السداد)
    for p in db["purchases"]:
        if p["date"][:10] >= start and p["product_id"]:
            bought.append(p)
    sales_total = add_up(db["invoices"], "total", start)
    sales_paid = add_up(db["invoices"], "paid", start)
    bought_total = add_up(bought, "total")
    bought_paid = add_up(bought, "paid")
    supplier_debts = 0
    for s in db["suppliers"]:
        supplier_debts += purchases.supplier_balance(db, s["supplier_id"])

    rows = [("صافي المبيعات", f"{total_sales(db, start):.2f}"),
            ("مبيعات مدفوعة وقت البيع", f"{sales_paid:.2f}"),
            ("مبيعات آجلة", f"{sales_total - sales_paid:.2f}"),
            ("عدد فواتير المبيعات", count_sales(db, start)),
            ("عدد المرتجعات", count_rows(db["returns"], start)),
            ("إجمالي المشتريات", f"{bought_total:.2f}"),
            ("مشتريات آجلة", f"{bought_total - bought_paid:.2f}"),
            ("عدد فواتير المشتريات", len(bought)),
            ("المصروفات", f"{add_up(db['expenses'], 'amount', start):.2f}"),
            ("الأرباح", f"{profit(db, start):.2f}"),
            ("مديونيات العملاء", f"{customers.total_debts(db):.2f}"),
            ("مديونيات الموردين", f"{supplier_debts:.2f}")]
    for method in ["نقدي", "بطاقة", "تحويل"]:
        amount = 0
        for m in db["money"]:
            if m["method"] == method and m["kind"] == "بيع" and m["date"][:10] >= start:
                amount += m["amount"]
        rows.append(("مبيعات " + method, f"{amount:.2f}"))
    rows.append(("أكثر منتج مبيعاً", best_seller(db, start)))
    return rows


def export_report(rows):
    folder = os.path.join(os.path.dirname(storage.DATA_DIR), "reports_export")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, "report_" + storage.today() + ".csv")
    with open(path, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.writer(file)
        writer.writerow(["البيان", "القيمة"])
        writer.writerows(rows)
    return path


def shortcut_button(app, bar, text, screen):
    def open_screen():
        app["go"](screen)

    ui.button(bar, text, open_screen).pack(side="right", padx=4)


def show_dashboard(app, page):
    db = app["db"]
    day = storage.today()
    ui.title(page, "لوحة التحكم")
    debts = customers.total_debts(db)
    open_bookings = []
    ready = []
    for booking in db["bookings"]:
        if booking["status"] not in ["تم الاستلام", "ملغي"]:
            open_bookings.append(booking)
        if booking["status"] == "جاهز للاستلام":
            ready.append(booking)
    spent = 0
    for expense in db["expenses"]:
        if expense["date"].startswith(day):
            spent += expense["amount"]
    items = [("مبيعات اليوم", f"{total_sales(db, day):.2f}", ui.TEAL),
             ("فواتير اليوم", count_sales(db, day), ui.NAVY),
             ("المبالغ الآجلة", f"{debts:.2f}", ui.RED),
             ("الحجوزات", len(open_bookings), ui.NAVY),
             ("جاهزة للاستلام", len(ready), ui.GREEN),
             ("مصروفات اليوم", f"{spent:.2f}", ui.AMBER),
             ("منتجات قاربت تخلص", len(low_stock(db)), ui.AMBER),
             ("فواتير معلقة", len(db["held"]), ui.GRAY)]
    ui.cards(page, items)

    bar = ui.toolbar(page)
    for text, screen in [("بيع جديد (F1)", "بيع جديد"), ("العملاء والتحصيل", "العملاء"),
                         ("المنتجات", "المنتجات"), ("الحجوزات", "الحجوزات"), ("الفواتير المعلقة", "المعلقة")]:
        shortcut_button(app, bar, text, screen)

    ui.tk.Label(page, text="يحتاج إلى انتباه", font=ui.BOLD, bg=ui.BG, fg=ui.NAVY).pack(anchor="e", padx=16)
    alerts = []
    for p in low_stock(db):
        alerts.append(["🔴 مخزون منخفض", f"{p['name']} — {p['stock']} قطعة"])
    for c in db["customers"]:
        owed = customers.balance(db, c["customer_id"])
        if owed > 0:
            alerts.append(["🟡 مبلغ مستحق", f"{c['name']} — {owed:.2f}"])
    for b in ready:
        alerts.append(["🟢 حجز جاهز", f"{b['booking_id']} — {b['customer']}"])
    rows = []
    for number in range(len(alerts)):
        rows.append((str(number), alerts[number]))
    tree = ui.table(page, ["التنبيه", "التفاصيل"], rows, height=6)
    tree.column("c1", width=500)


def show_reports(app, page):
    db = app["db"]
    ui.title(page, "التقارير")
    bar = ui.toolbar(page)
    from datetime import date, timedelta
    periods = {"اليوم": storage.today(), "آخر 7 أيام": str(date.today() - timedelta(days=6)),
               "الشهر ده": storage.today()[:8] + "01", "الكل": ""}
    choice = ui.ttk.Combobox(bar, values=list(periods), state="readonly", font=ui.FONT, justify="right")
    choice.set("الكل")
    choice.pack(side="right", padx=6)
    ui.tk.Label(bar, text="الفترة:", bg=ui.BG, font=ui.BOLD).pack(side="right")

    def rows():
        result = []
        for name, value in report_rows(db, periods[choice.get()]):
            result.append((name, [name, value]))
        return result

    tree = ui.table(page, ["البيان", "القيمة"], rows(), height=16)
    def on_period(event):
        ui.fill(tree, rows())

    choice.bind("<<ComboboxSelected>>", on_period)

    def export():
        path = export_report(report_rows(db, periods[choice.get()]))
        ui.show_result("", "اتحفظ في:\n" + path)

    ui.button(bar, "تصدير CSV", export).pack(side="left")
