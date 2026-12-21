# storage.py
# قراءة وحفظ كل البيانات في ملفات CSV

import csv
import os
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")

# اسم كل ملف وأعمدته
TABLES = {
    "products": ["product_id", "name", "category", "barcodes", "cost", "price", "stock", "min_stock", "supplier"],
    "sales": ["sale_id", "date", "product_id", "product_name", "quantity", "unit_price", "line_total", "discount", "cost"],
    "invoices": ["sale_id", "date", "user", "customer_id", "subtotal", "discount", "total", "paid"],
    "customers": ["customer_id", "name", "phone", "address", "credit_limit"],
    "payments": ["payment_id", "date", "customer_id", "amount", "method", "user"],
    "returns": ["return_id", "date", "sale_id", "product_id", "quantity", "amount", "cost", "from_debt", "reason", "user"],
    "held": ["hold_id", "date", "user", "customer_id", "items"],
    "bookings": ["booking_id", "date", "customer", "phone", "product_id", "quantity", "total", "deposit", "expected", "status", "notes"],
    "suppliers": ["supplier_id", "name", "phone", "address"],
    "purchases": ["purchase_id", "date", "supplier_id", "product_id", "quantity", "cost", "total", "paid", "user"],
    "expenses": ["expense_id", "date", "type", "amount", "user", "notes"],
    "money": ["date", "kind", "amount", "method", "user", "ref"],
    "shifts": ["shift_id", "opened", "user", "opening", "closed", "expected", "actual", "difference"],
    "users": ["username", "password", "role"],
    "log": ["date", "user", "action", "details"],
}

# الأعمدة اللي لازم تتحول لأرقام بعد القراءة
WHOLE_NUMBERS = ["quantity", "stock", "min_stock"]
DECIMALS = ["cost", "price", "unit_price", "line_total", "discount", "subtotal", "total", "paid",
            "credit_limit", "amount", "from_debt", "deposit", "opening",
            "actual", "difference"]


def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def today():
    return datetime.now().strftime("%Y-%m-%d")


def convert_row(table, row):
    """تحويل النصوص لأرقام. لو الصف بايظ هيطلع ValueError."""
    for column in TABLES[table]:
        value = row.get(column) or ""
        if column in WHOLE_NUMBERS:
            value = int(value or 0)
        elif column in DECIMALS:
            value = float(value or 0)
        # العمود expected في الحجوزات تاريخ، وفي الوردية رقم
        elif column == "expected" and table == "shifts":
            value = float(value or 0)
        row[column] = value
    return row


def load_table(table):
    path = os.path.join(DATA_DIR, table + ".csv")
    rows = []
    try:
        with open(path, newline="", encoding="utf-8-sig") as file:
            for row in csv.DictReader(file):
                try:
                    rows.append(convert_row(table, row))
                except ValueError:
                    print("Warning: bad row skipped in", table, row)
    except FileNotFoundError:
        pass    # أول تشغيل: نبدأ ببيانات فاضية
    return rows


def load_all():
    """يرجع قاموس فيه كل البيانات. المنتجات قاموس مفتاحه رقم المنتج."""
    db = {}
    for table in TABLES:
        db[table] = load_table(table)
    products = {}
    for row in db["products"]:
        products[row["product_id"]] = row
    db["products"] = products
    if not db["users"]:
        db["users"] = [{"username": "owner", "password": "1234", "role": "owner"}]
    return db


def save(db, table):
    """حفظ جدول واحد في ملفه."""
    os.makedirs(DATA_DIR, exist_ok=True)
    rows = db[table]
    if table == "products":
        rows = rows.values()
    path = os.path.join(DATA_DIR, table + ".csv")
    # بنكتب في ملف مؤقت الأول عشان البيانات متضيعش لو البرنامج قفل فجأة
    with open(path + ".tmp", "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=TABLES[table])
        writer.writeheader()
        writer.writerows(rows)
    os.replace(path + ".tmp", path)


def next_id(rows, column, prefix):
    """رقم جديد زي S0001 = أكبر رقم موجود + 1"""
    biggest = 0
    for row in rows:
        number = row[column][len(prefix):]
        if number.isdigit() and int(number) > biggest:
            biggest = int(number)
    return prefix + str(biggest + 1).zfill(4)
