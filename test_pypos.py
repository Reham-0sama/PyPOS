# test_pypos.py
# اختبارات الخطة (T1 - T14) وشوية اختبارات زيادة. بتشتغل على فولدر مؤقت.

import os
import tempfile
import time

import storage
import users
import products
import sales
import customers
import invoices
import bookings
import money
import reports

passed = []


def check(name, condition):
    passed.append(bool(condition))
    if condition:
        print("PASS -", name)
    else:
        print("FAIL -", name)


def product(product_id, name, price, stock, barcodes=""):
    return {"product_id": product_id, "name": name, "category": "", "barcodes": barcodes, "cost": "5",
            "price": str(price), "stock": str(stock), "min_stock": "5", "supplier": ""}


def main():
    storage.DATA_DIR = os.path.join(tempfile.mkdtemp(), "data")
    db = storage.load_all()
    check("T14 missing data files: starts empty, no crash", db["products"] == {})
    check("T1  wrong login is rejected", users.login(db, "owner", "0000") is None)

    products.add_product(db, product("P001", "Charger", 35, 40), "test")
    products.add_product(db, product("P002", "USB cable", 7.5, 25), "test")
    check("T2  duplicate product ID rejected", products.add_product(db, product("P001", "x", 1, 1), "test"))
    check("T3  price -5 and 0 rejected", products.add_product(db, product("P003", "x", -5, 1), "test")
          and products.add_product(db, product("P003", "x", 0, 1), "test"))
    check("T4  search by part of the name", products.search_products(db, "char")[0]["product_id"] == "P001")
    check("T5  letters as quantity rejected", sales.to_whole("abc", "qty", 1)[1])
    cart = []
    check("T6  quantity above stock rejected", sales.add_to_cart(db, cart, "P002", 30))
    sales.add_to_cart(db, cart, "P001", 2)
    sales.add_to_cart(db, cart, "P002", 1)
    check("T7  total is 77.50", sales.cart_totals(cart)[2] == 77.5)
    low = sales.complete_sale(db, cart, "", {"نقدي": 50.0}, "test")
    sale_id, change, error = sales.complete_sale(db, cart, "", {"نقدي": 100.0}, "test")
    check("T8  50 rejected, 100 accepted, change 22.50", low[2] and not error and change == 22.5)
    check("T9  stock reduced 40 -> 38", db["products"]["P001"]["stock"] == 38)
    receipt = os.path.join(os.path.dirname(storage.DATA_DIR), "receipts", f"receipt_{sale_id}.txt")
    check("T10 receipt file created", os.path.exists(receipt))
    check("T11 empty sale: nothing saved", sales.complete_sale(db, [], "", {}, "test")[2] and len(db["invoices"]) == 1)
    check("T12 reports: total and best seller",
          reports.total_sales(db) == 77.5 and reports.best_seller(db) == "Charger")
    again = storage.load_all()
    check("T13 data kept after restart", again["products"]["P001"]["stock"] == 38 and len(again["sales"]) == 2)

    check("barcode generated automatically", db["products"]["P001"]["barcodes"])
    customers.add_customer(db, {"name": "Ali", "phone": "01011111111", "address": "", "credit_limit": "100"})
    cart = []
    sales.add_to_cart(db, cart, "P001", 4)    # 140
    check("credit limit enforced", sales.complete_sale(db, cart, "C0001", {}, "test")[2])
    time.sleep(1.1)    # عشان حركات قبل الوردية متتحسبش فيها
    money.start_shift(db, 500.0, "test")
    sale_id = sales.complete_sale(db, cart, "C0001", {"نقدي": 60.0}, "test")[0]
    check("credit sale recorded (80 remaining)", customers.balance(db, "C0001") == 80)
    customers.collect(db, "C0001", 30.0, "نقدي", "test")
    check("debt collection (50 remaining)", customers.balance(db, "C0001") == 50)
    cash_back = invoices.make_return(db, sale_id, "P001", 2, "test", True, "test")[0]    # 70
    check("return reduces debt first", cash_back == 20 and customers.balance(db, "C0001") == 0)
    cart = []
    sales.add_to_cart(db, cart, "P002", 2)
    sales.hold_sale(db, cart, "", "test")
    new_cart = []
    sales.resume_sale(db, new_cart, "H0001")
    check("hold and resume invoice", new_cart[0]["qty"] == 2 and db["held"] == [])
    bookings.add_booking(db, {"customer": "Mona", "phone": "01022222222", "product": "P001", "quantity": "1",
                              "deposit": "10", "expected": "", "notes": ""}, "test")
    check("pickup blocked before ready", bookings.pick_up(db, "B0001", "نقدي", "test"))
    bookings.change_status(db, "B0001", bookings.READY, "test")
    check("booking pickup makes invoice", bookings.pick_up(db, "B0001", "نقدي", "test") == "")
    money.add_expense(db, "نقل", 15.0, "", "test")
    # 500 + 60 + 30 - 20 + 10 + 25 - 15
    money.close_shift(db, 590.0, "test")
    check("shift close difference", db["shifts"][0]["expected"] == 590 and db["shifts"][0]["difference"] == 0)
    print(f"\n{sum(passed)} / {len(passed)} passed")


if __name__ == "__main__":
    main()
