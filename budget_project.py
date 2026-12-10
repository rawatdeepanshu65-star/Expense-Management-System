import csv
import os
import random
import statistics


CSV_FILE = "expenses_data.csv"
REPORT_FILE = "insights_summary.txt"


class BudgetError(Exception):
    pass


class Record:
    def __init__(self, category, amount, note):
        self.category = category
        self.amount = float(amount)
        self.note = note

    def kind(self):
        return "Record"

    def signed_amount(self):
        return self.amount


class Expense(Record):
    def kind(self):
        return "Expense"

    def signed_amount(self):
        return -self.amount


class Income(Record):
    def kind(self):
        return "Income"

    def signed_amount(self):
        return self.amount


def make_sample_data(filename=CSV_FILE, count=55):
    cats = ["Food", "Travel", "Books", "Fun", "Bills"]
    inc_cats = ["Allowance", "Freelance"]
    rows = []
    for i in range(1, count + 1):
        if i % 5 == 0:
            c = random.choice(inc_cats)
            amt = round(random.uniform(500, 3000), 2)
            rec = Income(c, amt, f"Income #{i}")
        else:
            c = random.choice(cats)
            amt = round(random.uniform(50, 1200), 2)
            rec = Expense(c, amt, f"Spend #{i}")
        rows.append({"type": rec.kind(), "category": rec.category, "amount": rec.amount, "note": rec.note})

    rows.append(dict(rows[0]))
    rows[1]["amount"] = ""

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["type", "category", "amount", "note"])
        writer.writeheader()
        writer.writerows(rows)


def load_records(filename=CSV_FILE):
    if not os.path.exists(filename):
        make_sample_data(filename)
    items = []
    with open(filename, "r", newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            try:
                amt = float(row["amount"])
            except (ValueError, TypeError):
                continue
            if amt <= 0:
                continue
            if row["type"] == "Income":
                items.append(Income(row["category"], amt, row["note"]))
            else:
                items.append(Expense(row["category"], amt, row["note"]))
    return items


def save_record(rec, filename=CSV_FILE):
    exists = os.path.exists(filename)
    with open(filename, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["type", "category", "amount", "note"])
        if not exists:
            writer.writeheader()
        writer.writerow({"type": rec.kind(), "category": rec.category, "amount": rec.amount, "note": rec.note})


def sum_recursive(values, idx=0):
    if idx >= len(values):
        return 0.0
    return values[idx] + sum_recursive(values, idx + 1)


def analyze_and_save(records, budgets):
    seen = set()
    clean = []
    for r in records:
        key = (r.kind(), r.category, r.amount, r.note)
        if key not in seen:
            seen.add(key)
            clean.append(r)

    expenses = [r for r in clean if isinstance(r, Expense)]
    incomes = [r for r in clean if isinstance(r, Income)]

    by_cat = {}
    for e in expenses:
        by_cat[e.category] = by_cat.get(e.category, 0.0) + e.amount

    exp_vals = [e.amount for e in expenses]
    total_exp = sum_recursive(exp_vals)
    total_inc = sum_recursive([i.amount for i in incomes])
    avg_exp = statistics.mean(exp_vals) if exp_vals else 0.0
    med_exp = statistics.median(exp_vals) if exp_vals else 0.0

    sorted_cats = sorted(by_cat.items(), key=lambda pair: pair[1], reverse=True)
    lines = [
        "EXPENSE SUMMARY",
        f"Clean records: {len(clean)}",
        f"Total Income: {total_inc:.2f}",
        f"Total Expense: {total_exp:.2f}",
        f"Net Savings: {total_inc - total_exp:.2f}",
        f"Mean Expense: {avg_exp:.2f} | Median Expense: {med_exp:.2f}",
        "Category Totals:",
    ]
    for cat, total in sorted_cats:
        cap = budgets.get(cat, 0.0)
        lines.append(f"  {cat}: {total:.2f} (Budget: {cap:.2f})")

    with open(REPORT_FILE, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("\n" + "\n".join(lines))
    print(f"Wrote {REPORT_FILE}")


def main():
    budgets = {"Food": 12000.0, "Travel": 6000.0, "Books": 5000.0, "Fun": 5000.0, "Bills": 6000.0}
    records = load_records()

    while True:
        print("\n1. Add Expense  2. Add Income  3. Show Summary & Report  4. Reset Data  5. Exit")
        choice = input("Choice: ").strip()

        if choice in ("1", "2"):
            try:
                cat = input("Category: ").strip().title()
                if not cat:
                    raise ValueError("Category required.")
                amt = float(input("Amount: ").strip())
                if amt <= 0:
                    raise ValueError("Amount must be positive.")
                note = input("Note: ").strip() or "General"

                if choice == "1":
                    current_cat = sum_recursive([r.amount for r in records if isinstance(r, Expense) and r.category == cat])
                    limit = budgets.get(cat)
                    if limit is not None and current_cat + amt > limit:
                        raise BudgetError(f"{cat} limit ({limit}) exceeded.")
                    rec = Expense(cat, amt, note)
                else:
                    rec = Income(cat, amt, note)

                records.append(rec)
                save_record(rec)
                print("Saved.")
            except (ValueError, BudgetError) as err:
                print(f"Error: {err}")
        elif choice == "3":
            analyze_and_save(records, budgets)
        elif choice == "4":
            make_sample_data()
            records = load_records()
            print("Sample data reset.")
        elif choice == "5":
            break
        else:
            print("Invalid choice.")


if __name__ == "__main__":
    main()