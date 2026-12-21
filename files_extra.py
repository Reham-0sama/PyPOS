# files_extra.py
# الإيصالات، سجل العمليات، حركة الفلوس، والنسخ الاحتياطي

import os
import shutil
from datetime import datetime
import storage


def add_log(db, user, action, details=""):
    db["log"].append({"date": storage.now(), "user": user, "action": action, "details": details})
    storage.save(db, "log")


def add_money(db, kind, amount, method, user, ref=""):
    """أي فلوس داخلة (+) أو خارجة (-) بتتسجل هنا."""
    if amount == 0:
        return
    db["money"].append({"date": storage.now(), "kind": kind, "amount": round(amount, 2),
                        "method": method, "user": user, "ref": ref})
    storage.save(db, "money")


def receipt_text(invoice, lines, customer_name, payments):
    """بيبني نص الإيصال."""
    text = []
    text.append("PyPOS - Electronics Store")
    text.append("=" * 34)
    text.append(f"فاتورة: {invoice['sale_id']}")
    text.append(f"التاريخ: {invoice['date']}")
    text.append(f"الكاشير: {invoice['user']}")
    text.append(f"العميل: {customer_name}")
    text.append("-" * 34)
    for line in lines:
        text.append(line["product_name"])
        text.append(f"   {line['quantity']} x {line['unit_price']:.2f} = {line['line_total']:.2f}")
    text.append("-" * 34)
    text.append(f"الإجمالي قبل الخصم: {invoice['subtotal']:.2f}")
    text.append(f"الخصم: {invoice['discount']:.2f}")
    text.append(f"الإجمالي النهائي: {invoice['total']:.2f} ج.م")
    for method, amount in payments.items():
        if amount > 0:
            text.append(f"{method}: {amount:.2f}")
    text.append(f"المتبقي (آجل): {invoice['total'] - invoice['paid']:.2f}")
    text.append("=" * 34)
    text.append("شكراً لزيارتكم - JOE INDUSTRIES")
    return "\n".join(text)


def save_receipt(text, sale_id):
    folder = os.path.join(os.path.dirname(storage.DATA_DIR), "receipts")
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"receipt_{sale_id}.txt")
    with open(path, "w", encoding="utf-8-sig") as file:
        file.write(text)
    return path


def backup_data():
    """نسخة من فولدر data بتاريخ ووقت."""
    if not os.path.exists(storage.DATA_DIR):
        return ""
    name = datetime.now().strftime("backup_%Y%m%d_%H%M%S")
    target = os.path.join(os.path.dirname(storage.DATA_DIR), "backups", name)
    shutil.copytree(storage.DATA_DIR, target, dirs_exist_ok=True)
    return target
