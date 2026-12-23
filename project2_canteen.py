"""Canteen sales cleaning and investigation for registration number ending in 035.

Expected input shape:
  sales: dictionaries with bill_id, date, cashier, item, quantity, price
         or rows in that same order.
  prices: dictionaries with item, date, price or rows in that same order.
Column-name aliases are accepted; see get_field() if your supplied file uses
different names.
"""

from datetime import date


d1 = 0
d2 = 3
d3 = 5

WORD_QUANTITIES = {
    "one": 1,
    "two": 2,
    "three": 3,
}

SALE_ALIASES = {
    "bill_id": ("bill_id", "bill", "billid", "invoice", "invoice_id"),
    "date": ("date", "sale_date", "bill_date"),
    "cashier": ("cashier", "cashier_name", "staff"),
    "item": ("item", "item_name", "product", "product_name"),
    "quantity": ("quantity", "qty", "count"),
    "price": ("price", "recorded_price", "unit_price"),
}

PRICE_ALIASES = {
    "item": ("item", "item_name", "product", "product_name"),
    "date": ("date", "effective_date", "start_date"),
    "price": ("price", "list_price", "unit_price"),
}


def clean_item_name(value):
    return " ".join(str(value).split()).casefold()


def clean_quantity(value):
    text = " ".join(str(value).split()).casefold()
    if text in WORD_QUANTITIES:
        return WORD_QUANTITIES[text]
    return int(text)


def clean_price(value):
    text = " ".join(str(value).split()).casefold()
    if not text:
        return None
    if text.startswith("rs."):
        text = text[3:].strip()
    elif text.startswith("rs "):
        text = text[3:].strip()
    return int(text.replace(",", ""))


def clean_date(value):
    text = " ".join(str(value).split())
    if len(text) == 10 and text[4] == "-" and text[7] == "-":
        year, month, day = int(text[0:4]), int(text[5:7]), int(text[8:10])
    elif len(text) == 10 and text[2] == "/" and text[5] == "/":
        day, month, year = int(text[0:2]), int(text[3:5]), int(text[6:10])
    else:
        raise ValueError("Use YYYY-MM-DD or DD/MM/YYYY.")
    return date(year, month, day).isoformat()


def clean_label(value):
    return " ".join(str(value).split()).casefold()


def get_field(row, field, aliases, position):
    if isinstance(row, dict):
        normalized = {}
        for key in row:
            normalized[clean_label(key)] = row[key]
        for alias in aliases[field]:
            if alias in normalized:
                return str(normalized[alias]).strip()
        raise ValueError("Missing column: " + field)

    if isinstance(row, (list, tuple)):
        if position >= len(row):
            raise ValueError("Row is missing column: " + field)
        return str(row[position]).strip()
    raise ValueError("Each row must be a dictionary or a list/tuple.")


def get_sale_fields(row):
    return {
        "bill_id": get_field(row, "bill_id", SALE_ALIASES, 0),
        "date_text": get_field(row, "date", SALE_ALIASES, 1),
        "cashier": get_field(row, "cashier", SALE_ALIASES, 2),
        "item_text": get_field(row, "item", SALE_ALIASES, 3),
        "quantity_text": get_field(row, "quantity", SALE_ALIASES, 4),
        "price_text": get_field(row, "price", SALE_ALIASES, 5),
    }


def get_price_fields(row):
    return {
        "item_text": get_field(row, "item", PRICE_ALIASES, 0),
        "date_text": get_field(row, "date", PRICE_ALIASES, 1),
        "price_text": get_field(row, "price", PRICE_ALIASES, 2),
    }


def build_price_list(raw_prices):
    clean_prices = []
    for raw_row in raw_prices:
        fields = get_price_fields(raw_row)
        item = clean_item_name(fields["item_text"])
        effective_date = clean_date(fields["date_text"])
        price = clean_price(fields["price_text"])
        if not item or price is None:
            raise ValueError("Every price row needs an item and a numeric price.")
        clean_prices.append(
            {"item": item, "date": effective_date, "price": price}
        )
    return clean_prices


def get_list_price(item_name, sale_date, price_list):
    wanted_item = clean_item_name(item_name)
    wanted_date = clean_date(sale_date)
    selected_price = None
    selected_date = ""
    for price_row in price_list:
        if (price_row["item"] == wanted_item
                and price_row["date"] <= wanted_date
                and price_row["date"] >= selected_date):
            selected_price = price_row["price"]
            selected_date = price_row["date"]
    return selected_price


def duplicate_key(raw_row, price_list):
    """Make comparable keys even when a row has a field that later gets rejected."""
    try:
        fields = get_sale_fields(raw_row)
    except ValueError:
        return ("unreadable", repr(raw_row))

    bill_id = " ".join(fields["bill_id"].split()).casefold()
    cashier = clean_label(fields["cashier"])
    item = clean_item_name(fields["item_text"])
    try:
        sale_date = clean_date(fields["date_text"])
    except (ValueError, TypeError):
        sale_date = clean_label(fields["date_text"])
    try:
        quantity = clean_quantity(fields["quantity_text"])
    except (ValueError, TypeError):
        quantity = clean_label(fields["quantity_text"])
    try:
        price = clean_price(fields["price_text"])
        if price is None and sale_date:
            price = get_list_price(item, sale_date, price_list)
    except (ValueError, TypeError):
        price = clean_label(fields["price_text"])
    return (bill_id, sale_date, cashier, item, quantity, price)


def prepare_sale(raw_row, price_list):
    fields = get_sale_fields(raw_row)
    bill_id = " ".join(fields["bill_id"].split())
    cashier = " ".join(fields["cashier"].split())
    item = clean_item_name(fields["item_text"])
    sale_date = clean_date(fields["date_text"])
    quantity = clean_quantity(fields["quantity_text"])
    if not bill_id:
        raise ValueError("Bill ID is blank.")
    if not cashier:
        raise ValueError("Cashier is blank.")
    if not item:
        raise ValueError("Item name is blank.")
    if not sale_date.startswith("2026-11-"):
        raise ValueError("Sale date must be in November 2026.")
    if quantity == 0:
        raise ValueError("Quantity 0 is rejected.")

    list_price = get_list_price(item, sale_date, price_list)
    if list_price is None:
        raise ValueError("No list price exists for this item on that date.")
    recorded_price = clean_price(fields["price_text"])
    if recorded_price is None:
        recorded_price = list_price

    return {
        "bill_id": bill_id,
        "date": sale_date,
        "cashier": cashier,
        "item": item,
        "quantity": quantity,
        "price": recorded_price,
    }


def clean_sales(raw_sales, price_list):
    accepted_candidates = []
    rejected = []
    duplicates = []
    seen = set()

    for raw_row in raw_sales:
        key = duplicate_key(raw_row, price_list)
        if key in seen:
            duplicates.append(raw_row)
            continue
        seen.add(key)

        try:
            sale = prepare_sale(raw_row, price_list)
            accepted_candidates.append(sale)
        except (ValueError, TypeError) as error:
            rejected.append({"row": raw_row, "reason": str(error)})

    positive_sales = set()
    for sale in accepted_candidates:
        if sale["quantity"] > 0:
            positive_sales.add((sale["bill_id"], sale["item"]))

    accepted = []
    for sale in accepted_candidates:
        if sale["quantity"] < 0 and (sale["bill_id"], sale["item"]) not in positive_sales:
            rejected.append(
                {
                    "row": sale,
                    "reason": "Refund has no sale of this item in the same bill.",
                }
            )
        else:
            accepted.append(sale)

    return accepted, rejected, duplicates


def insertion_rank(item_totals):
    """Rank by net quantity, then revenue, without sort() or sorted()."""
    ranked = []
    for item in item_totals:
        position = len(ranked)
        while position > 0:
            previous = ranked[position - 1]
            comes_before = (
                item_totals[item]["quantity"] > item_totals[previous]["quantity"]
                or (
                    item_totals[item]["quantity"]
                    == item_totals[previous]["quantity"]
                    and item_totals[item]["revenue"]
                    > item_totals[previous]["revenue"]
                )
            )
            if not comes_before:
                break
            position -= 1
        ranked.insert(position, item)
    return ranked


def find_together_pairs(accepted):
    items_by_bill = {}
    for sale in accepted:
        if sale["quantity"] <= 0:
            continue
        if sale["bill_id"] not in items_by_bill:
            items_by_bill[sale["bill_id"]] = set()
        items_by_bill[sale["bill_id"]].add(sale["item"])

    pair_counts = {}
    for bill_id in items_by_bill:
        bill_items = list(items_by_bill[bill_id])
        for first_index in range(len(bill_items)):
            for second_index in range(first_index + 1, len(bill_items)):
                first = bill_items[first_index]
                second = bill_items[second_index]
                if first > second:
                    first, second = second, first
                pair = (first, second)
                pair_counts[pair] = pair_counts.get(pair, 0) + 1
    return pair_counts


def analyze_sales(accepted, price_list):
    total_revenue = 0
    daily_revenue = {}
    item_totals = {}
    undercharged_by_cashier = {}
    cashier_names = {}
    bills_by_cashier = {}

    for day_number in range(1, 31):
        day = "2026-11-" + str(day_number).zfill(2)
        daily_revenue[day] = 0

    for sale in accepted:
        line_revenue = sale["quantity"] * sale["price"]
        total_revenue += line_revenue
        daily_revenue[sale["date"]] = daily_revenue.get(sale["date"], 0) + line_revenue

        if sale["item"] not in item_totals:
            item_totals[sale["item"]] = {"quantity": 0, "revenue": 0}
        item_totals[sale["item"]]["quantity"] += sale["quantity"]
        item_totals[sale["item"]]["revenue"] += line_revenue

        if sale["quantity"] > 0:
            list_price = get_list_price(sale["item"], sale["date"], price_list)
            difference = max(0, list_price - sale["price"]) * sale["quantity"]
            if difference:
                cashier = " ".join(sale["cashier"].split()).casefold()
                if cashier not in cashier_names:
                    cashier_names[cashier] = " ".join(sale["cashier"].split())
                undercharged_by_cashier[cashier] = (
                    undercharged_by_cashier.get(cashier, 0) + difference
                )
                bill_key = (cashier, sale["bill_id"])
                bills_by_cashier[bill_key] = (
                    bills_by_cashier.get(bill_key, 0) + difference
                )

    best_day = None
    worst_day = None
    if accepted:
        best_day = max(daily_revenue, key=daily_revenue.get)
        worst_day = min(daily_revenue, key=daily_revenue.get)

    pairs = find_together_pairs(accepted)
    most_common_pair = None
    most_common_count = 0
    for pair in pairs:
        if pairs[pair] > most_common_count:
            most_common_pair = pair
            most_common_count = pairs[pair]

    suspicious_cashier = None
    suspicious_total = 0
    for cashier in undercharged_by_cashier:
        if undercharged_by_cashier[cashier] > suspicious_total:
            suspicious_cashier = cashier
            suspicious_total = undercharged_by_cashier[cashier]

    proof_bills = []
    if suspicious_cashier is not None:
        remaining_bills = {}
        for (cashier, bill_id) in bills_by_cashier:
            if cashier == suspicious_cashier:
                remaining_bills[bill_id] = bills_by_cashier[(cashier, bill_id)]
        for unused in range(3):
            best_bill = None
            for bill_id in remaining_bills:
                if (best_bill is None
                        or remaining_bills[bill_id] > remaining_bills[best_bill]):
                    best_bill = bill_id
            if best_bill is None:
                break
            proof_bills.append((best_bill, remaining_bills.pop(best_bill)))

    return {
        "total_revenue": total_revenue,
        "daily_revenue": daily_revenue,
        "item_totals": item_totals,
        "best_day": best_day,
        "worst_day": worst_day,
        "most_common_pair": most_common_pair,
        "most_common_pair_count": most_common_count,
        "suspicious_cashier": (
            cashier_names[suspicious_cashier]
            if suspicious_cashier is not None
            else None
        ),
        "suspicious_cashier_key": suspicious_cashier,
        "undercharged_total": suspicious_total,
        "proof_bills": proof_bills,
    }


def run_tests():
    tests = [
        ("Item names ignore capitals and extra spaces",
         lambda: clean_item_name("  Chicken   ROLL ") == "chicken roll"),
        ("Word quantities are converted",
         lambda: clean_quantity(" Two ") == 2),
        ("Negative quantities remain refunds",
         lambda: clean_quantity("-3") == -3),
        ("Zero quantity can be detected",
         lambda: clean_quantity("0") == 0),
        ("Rs. prices are converted",
         lambda: clean_price(" Rs. 1,200 ") == 1200),
        ("Blank prices use None before lookup",
         lambda: clean_price("   ") is None),
        ("Both date formats become YYYY-MM-DD",
         lambda: clean_date("03/11/2026") == clean_date("2026-11-03")),
        ("Invalid calendar dates are rejected",
         lambda: invalid_date_is_rejected()),
    ]

    print("Project 2 cleaning tests")
    for name, test in tests:
        try:
            passed = test()
        except (AssertionError, TypeError, ValueError):
            passed = False
        print(("PASS" if passed else "FAIL") + " - " + name)


def invalid_date_is_rejected():
    try:
        clean_date("31/11/2026")
    except ValueError:
        return True
    return False


def print_report(accepted, rejected, duplicates, raw_total, price_list):
    print("\nData check")
    print("Input rows:", raw_total)
    print("Accepted:", len(accepted))
    print("Rejected:", len(rejected))
    print("Duplicates:", len(duplicates))
    print(
        "Reconciliation:",
        raw_total == len(accepted) + len(rejected) + len(duplicates),
    )
    for rejected_row in rejected:
        print("Rejected:", rejected_row["reason"], "|", rejected_row["row"])

    report = analyze_sales(accepted, price_list)
    print("\nSales investigation")
    print("Net revenue: Rs.", report["total_revenue"])
    print("Daily revenue:")
    for sale_day in report["daily_revenue"]:
        print(" ", sale_day, ": Rs.", report["daily_revenue"][sale_day])

    if report["best_day"] is None:
        print("Best/worst day: no accepted sales.")
    else:
        print(
            "Best day:", report["best_day"],
            "(Rs.", report["daily_revenue"][report["best_day"]], ")"
        )
        print(
            "Worst day:", report["worst_day"],
            "(Rs.", report["daily_revenue"][report["worst_day"]], ")"
        )

    print("\nItems ranked by net quantity (then revenue)")
    for item in insertion_rank(report["item_totals"]):
        totals = report["item_totals"][item]
        print(
            item, "| net quantity:", totals["quantity"],
            "| net revenue: Rs.", totals["revenue"]
        )

    if report["most_common_pair"] is None:
        print("\nNo pair of different items appeared together.")
    else:
        print(
            "\nMost often bought together:",
            report["most_common_pair"][0], "and",
            report["most_common_pair"][1],
            "-", report["most_common_pair_count"], "bill(s)"
        )

    if report["suspicious_cashier"] is None:
        print("\nNo under-charging was found.")
    else:
        print(
            "\nSuspicious cashier:", report["suspicious_cashier"],
            "| total under-charged: Rs.", report["undercharged_total"]
        )
        print("Proof bill IDs (up to 3, highest difference first):")
        for bill_id, amount in report["proof_bills"]:
            print(" ", bill_id, "- Rs.", amount)


def main():
    run_tests()
    try:
        from importlib import import_module

        class_data = import_module("data_035")
        sales, prices = class_data.sales, class_data.prices
    except ModuleNotFoundError as error:
        if error.name != "data_035":
            raise
        print(
            "\nThe file data_035.py is not beside this program yet. "
            "Place your class data file in this folder and run again."
        )
        return

    try:
        price_list = build_price_list(prices)
    except (TypeError, ValueError) as error:
        print("Could not read the price list:", error)
        return

    accepted, rejected, duplicates = clean_sales(sales, price_list)
    print_report(accepted, rejected, duplicates, len(sales), price_list)


if __name__ == "__main__":
    main()
