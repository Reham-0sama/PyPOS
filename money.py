# money.py
# المصروفات وإغلاق الوردية

import ui
import storage
from files_extra import add_log, add_money
from validation import to_number

EXPENSE_TYPES = ["كهرباء", "مياه", "صيانة", "نقل", "مرتبات", "أخرى"]


def add_expense(db, kind, amount, notes, user):
    expense_id = storage.next_id(db["expenses"], "expense_id", "E")
    db["expenses"].append({"expense_id": expense_id, "date": storage.now(), "type": kind,
                           "amount": amount, "user": user, "notes": notes})
    storage.save(db, "expenses")
    add_money(db, "مصروف", -amount, "نقدي", user, expense_id)
    add_log(db, user, "مصروف", f"{kind}: {amount:.2f}")
    return ""


def open_shift(db):
    """الوردية المفتوحة حالياً أو None"""
    for shift in db["shifts"]:
        if not shift["closed"]:
            return shift
    return None


def start_shift(db, opening, user):
    if open_shift(db):
        return "فيه وردية مفتوحة بالفعل"
    db["shifts"].append({"shift_id": storage.next_id(db["shifts"], "shift_id", "T"), "opened": storage.now(),
                         "user": user, "opening": opening, "closed": "", "expected": 0.0,
                         "actual": 0.0, "difference": 0.0})
    storage.save(db, "shifts")
    return ""


def expected_cash(db, shift):
    """رصيد أول الوردية + كل حركة نقدي بعد فتحها"""
    moves = 0
    for m in db["money"]:
        if m["method"] == "نقدي" and m["date"] >= shift["opened"]:
            moves += m["amount"]
    return round(shift["opening"] + moves, 2)


def close_shift(db, actual, user):
    shift = open_shift(db)
    if not shift:
        return "مفيش وردية مفتوحة"
    shift["expected"] = expected_cash(db, shift)
    shift["actual"] = actual
    shift["difference"] = round(actual - shift["expected"], 2)
    shift["closed"] = storage.now()
    storage.save(db, "shifts")
    add_log(db, user, "إغلاق وردية", f"الفرق {shift['difference']:.2f}")
    return ""


def show_expenses(app, page):
    db = app["db"]
    ui.title(page, "المصروفات")
    bar = ui.toolbar(page)
    rows = []
    for e in reversed(db["expenses"]):
        rows.append((e["expense_id"], [e["type"], f"{e['amount']:.2f}", e["date"], e["user"], e["notes"]]))
    ui.table(page, ["النوع", "المبلغ", "التاريخ", "الموظف", "ملاحظات"], rows)

    def add():
        def save(values):
            amount, error = to_number(values["amount"], "المبلغ", 0.01)
            if error:
                return error
            add_expense(db, values["type"], amount, values["notes"], app["user"]["username"])
            app["refresh"]()
            return ""

        ui.form("إضافة مصروف", [("type", "نوع المصروف", EXPENSE_TYPES[0], EXPENSE_TYPES),
                                ("amount", "المبلغ", ""), ("notes", "ملاحظات", "")], save)

    ui.button(bar, "+ إضافة مصروف", add).pack(side="right", padx=4)


def show_shift(app, page):
    db = app["db"]
    ui.title(page, "الوردية / الشيفت")
    shift = open_shift(db)
    if shift:
        ui.cards(page, [("رصيد أول الوردية", f"{shift['opening']:.2f}", ui.NAVY),
                        ("المفترض في الدرج", f"{expected_cash(db, shift):.2f}", ui.TEAL),
                        ("فتحها", shift["user"], ui.GRAY)], 3)
    bar = ui.toolbar(page)

    def ask(label, action):
        def save(values):
            amount, error = to_number(values["amount"], label)
            error = error or action(db, amount, app["user"]["username"])
            if not error:
                app["refresh"]()
            return error

        ui.form(label, [("amount", label, "")], save)

    if shift:
        def end():
            ask("الفلوس الموجودة فعلياً", close_shift)

        ui.button(bar, "إغلاق الوردية", end, ui.RED).pack(side="right")
    else:
        def begin():
            ask("رصيد أول الوردية", start_shift)

        ui.button(bar, "فتح وردية", begin, ui.GREEN).pack(side="right")
    rows = []
    for s in reversed(db["shifts"]):
        values = [s["shift_id"], s["user"], s["opened"], s["closed"] or "مفتوحة", f"{s['opening']:.2f}",
                  f"{s['expected']:.2f}", f"{s['actual']:.2f}", f"{s['difference']:.2f}"]
        rows.append((s["shift_id"], values))
    tree = ui.table(page, ["الرقم", "الموظف", "الفتح", "الإغلاق", "أول", "المفترض", "الموجود", "الفرق"], rows)
    tree.column("c2", width=150)
    tree.column("c3", width=150)
