# product_edit.py
# تعديل وحذف المنتجات

import ui
import storage
import products
from files_extra import add_log


def update_product(db, product_id, values, user):
    if product_id not in db["products"]:
        return "المنتج غير موجود"
    values["product_id"] = product_id    # رقم المنتج مبيتغيرش
    product, error = products.check_product(db, values, old_id=product_id)
    if error:
        return error
    old = db["products"][product_id]
    changes = []
    for column in ["price", "cost", "stock", "name"]:
        if old[column] != product[column]:
            changes.append(f"{column}: {old[column]} -> {product[column]}")
    db["products"][product_id] = product
    storage.save(db, "products")
    add_log(db, user, "تعديل منتج " + product_id, " | ".join(changes))
    return ""


def delete_product(db, product_id, user):
    if product_id not in db["products"]:
        return "المنتج غير موجود"
    for booking in db["bookings"]:
        if booking["product_id"] == product_id and booking["status"] not in ["تم الاستلام", "ملغي"]:
            return "المنتج عليه حجز مفتوح، مينفعش يتحذف"
    name = db["products"][product_id]["name"]
    del db["products"][product_id]
    storage.save(db, "products")
    add_log(db, user, "حذف منتج", name)
    return ""


def edit_window(app, tree):
    product_id = ui.selected(tree)
    if not product_id:
        return
    product = app["db"]["products"][product_id]

    def save(values):
        error = update_product(app["db"], product_id, values, app["user"]["username"])
        if not error:
            app["refresh"]()
        return error

    fields = products.product_fields(product)[1:]    # من غير خانة الرقم
    ui.form("تعديل " + product_id, fields, save)


def delete_window(app, tree):
    product_id = ui.selected(tree)
    if product_id and ui.confirm():
        if ui.show_result(delete_product(app["db"], product_id, app["user"]["username"])):
            app["refresh"]()
