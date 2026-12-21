# products.py
# إضافة وعرض والبحث عن المنتجات

import ui
import storage
import product_edit
from files_extra import add_log
from validation import to_number, to_whole, check_text


def find_by_code(db, code):
    """بحث مطابق برقم المنتج أو أي باركود من الباركودات بتاعته."""
    code = code.strip()
    for product in db["products"].values():
        if code.upper() == product["product_id"].upper() or code in product["barcodes"].split("|"):
            return product
    return None


def search_products(db, text):
    """بحث بجزء من الاسم أو التصنيف أو الرقم أو الباركود."""
    text = text.strip().lower()
    found = []
    for product in db["products"].values():
        all_text = " ".join([product["product_id"], product["name"], product["category"], product["barcodes"]])
        if text in all_text.lower():
            found.append(product)
    return found


def make_barcode(db):
    """باركود جديد مش مستخدم قبل كده."""
    number = 200000000001
    while find_by_code(db, str(number)):
        number += 1
    return str(number)


def check_product(db, values, old_id=""):
    """يتأكد من البيانات. يرجع (المنتج, "") أو (None, الخطأ)."""
    product_id = values["product_id"].strip().upper()
    error = check_text(product_id, "رقم المنتج") or check_text(values["name"], "اسم المنتج")
    if error:
        return None, error
    if not old_id and product_id in db["products"]:
        return None, "رقم المنتج مستخدم قبل كده"
    price, error = to_number(values["price"], "سعر البيع", 0.01)
    if error:
        return None, error
    cost, error = to_number(values["cost"], "سعر الشراء")
    if error:
        return None, error
    stock, error = to_whole(values["stock"], "الكمية")
    if error:
        return None, error
    min_stock, error = to_whole(values["min_stock"], "الحد الأدنى")
    if error:
        return None, error

    text = values["barcodes"].replace("،", ",").replace("|", ",")
    barcodes = []
    for part in text.split(","):
        if part.strip():
            barcodes.append(part.strip())
    for code in barcodes:
        owner = find_by_code(db, code)
        if owner and owner["product_id"] != old_id:
            return None, f"الباركود {code} مستخدم لمنتج تاني"
    if not barcodes:
        barcodes = [make_barcode(db)]

    if old_id:
        product_id = old_id
    product = {"product_id": product_id, "name": values["name"].strip(),
               "category": values["category"].strip(), "barcodes": "|".join(barcodes),
               "cost": cost, "price": price, "stock": stock, "min_stock": min_stock,
               "supplier": values["supplier"].strip()}
    return product, ""


def add_product(db, values, user):
    product, error = check_product(db, values)
    if error:
        return error
    db["products"][product["product_id"]] = product
    storage.save(db, "products")
    add_log(db, user, "إضافة منتج", product["name"])
    return ""


def product_fields(product):
    """خانات نافذة المنتج (بتستخدم في الإضافة والتعديل)."""
    return [("product_id", "رقم المنتج", product.get("product_id", "")),
            ("name", "اسم المنتج", product.get("name", "")),
            ("category", "التصنيف", product.get("category", "")),
            ("barcodes", "باركود (أكتر من واحد بفاصلة)", product.get("barcodes", "").replace("|", ", ")),
            ("cost", "سعر الشراء", product.get("cost", "")),
            ("price", "سعر البيع", product.get("price", "")),
            ("stock", "الكمية", product.get("stock", "0")),
            ("min_stock", "الحد الأدنى", product.get("min_stock", "5")),
            ("supplier", "المورد", product.get("supplier", ""))]


def stock_status(product):
    if product["stock"] == 0:
        return "🔴 نافد"
    if product["stock"] <= product["min_stock"]:
        return "🟡 منخفض"
    return "🟢 متوفر"


def product_rows(products):
    rows = []
    for p in products:
        values = [p["product_id"], p["name"], p["category"], f"{p['price']:.2f}", p["stock"], stock_status(p)]
        rows.append((p["product_id"], values))
    return rows


def show_products(app, page):
    db = app["db"]
    ui.title(page, "المنتجات والمخزون")
    bar = ui.toolbar(page)
    search = ui.tk.Entry(bar, font=ui.FONT, width=30, justify="right")
    search.pack(side="right", padx=6)
    ui.tk.Label(bar, text="بحث:", bg=ui.BG, font=ui.BOLD).pack(side="right")
    tree = ui.table(page, ["الرقم", "المنتج", "التصنيف", "سعر البيع", "الكمية", "الحالة"],
                    product_rows(db["products"].values()))
    tree.column("c1", width=240)
    def on_search(event):
        ui.fill(tree, product_rows(search_products(db, search.get())))

    search.bind("<KeyRelease>", on_search)

    def add():
        new_id = storage.next_id(list(db["products"].values()), "product_id", "P")

        def save(values):
            error = add_product(db, values, app["user"]["username"])
            if not error:
                app["refresh"]()
            return error

        ui.form("إضافة منتج", product_fields({"product_id": new_id}), save)

    # الكاشير يشوف بس، مايعدلش
    if app["user"]["role"] != "cashier":
        ui.button(bar, "+ إضافة منتج", add).pack(side="left", padx=4)
        def edit():
            product_edit.edit_window(app, tree)

        def delete():
            product_edit.delete_window(app, tree)

        ui.button(bar, "تعديل", edit, ui.NAVY).pack(side="left", padx=4)
        ui.button(bar, "حذف", delete, ui.RED).pack(side="left", padx=4)
