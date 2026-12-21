# make_demo_data.py
# يرجّع البرنامج لبيانات العرض. شغله مرة واحدة قبل المناقشة.
# تحذير: بيمسح الداتا الحالية (بياخد منها نسخة احتياطية الأول)

import os
import shutil
import storage
from files_extra import backup_data

PRODUCTS = [
    ("P0001", "سماعة بلوتوث", "صوتيات", "6221000000011", 320, 450, 25, 5),
    ("P0002", "شاحن سريع 33 وات", "إكسسوارات", "6221000000028|6221000000035", 180, 275, 40, 8),
    ("P0003", "كابل USB-C", "إكسسوارات", "6221000000042", 35, 70, 120, 15),
    ("P0004", "ماوس لاسلكي", "كمبيوتر", "6221000000059", 150, 230, 30, 5),
    ("P0005", "كيبورد ميكانيكال", "كمبيوتر", "6221000000066", 650, 900, 12, 3),
    ("P0006", "باور بانك 20000", "إكسسوارات", "6221000000073", 520, 750, 4, 5),
    ("P0007", "فلاشة 64 جيجا", "تخزين", "6221000000080", 140, 210, 50, 10),
    ("P0008", "تلفزيون 55 بوصة", "شاشات", "6221000000097", 14500, 17500, 3, 2),
    ("P0009", "راوتر واي فاي", "شبكات", "6221000000103", 700, 980, 9, 4),
    ("P0010", "ساعة ذكية", "إلكترونيات", "6221000000110", 900, 1350, 0, 3),
]


def main():
    if os.path.exists(storage.DATA_DIR):
        backup_data()
        shutil.rmtree(storage.DATA_DIR)
    db = storage.load_all()
    for p in PRODUCTS:
        db["products"][p[0]] = {"product_id": p[0], "name": p[1], "category": p[2], "barcodes": p[3],
                                "cost": float(p[4]), "price": float(p[5]), "stock": p[6],
                                "min_stock": p[7], "supplier": "النور للإلكترونيات"}
    db["users"] = [{"username": "owner", "password": "1234", "role": "owner"},
                   {"username": "manager", "password": "1234", "role": "manager"},
                   {"username": "cashier", "password": "1234", "role": "cashier"}]
    db["customers"] = [{"customer_id": "C0001", "name": "أحمد محمد", "phone": "01000000001",
                        "address": "السويس", "credit_limit": 5000.0},
                       {"customer_id": "C0002", "name": "سارة علي", "phone": "01000000002",
                        "address": "السويس", "credit_limit": 3000.0}]
    db["suppliers"] = [{"supplier_id": "V0001", "name": "النور للإلكترونيات", "phone": "01000000009",
                        "address": "القاهرة"}]
    for table in storage.TABLES:
        storage.save(db, table)
    print("Demo data is ready.")


if __name__ == "__main__":
    main()
