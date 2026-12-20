import re
from datetime import date
from decimal import Decimal


def norm(s):
    return re.sub(r"[\W_]", "", s.casefold())


def reference(s):
    return re.sub(r"^(?:invoice|inv)?0*(?=\d)", "", norm(s))


def clean(f):
    def strings(obj, keys):
        return {
            k: str(obj.get(k) if obj.get(k) is not None else "").strip()
            for k in keys.split()
        }

    if not isinstance(f.get("items"), list):
        raise TypeError()
    result = strings(f, "vendor number issued due currency subtotal tax total")
    result["items"] = [
        strings(row, "description qty price amount") for row in f["items"]
    ]
    if not isinstance(f.get("warnings", []), list):
        raise TypeError()
    result["warnings"] = list(map(str, f.get("warnings", [])))
    return result


def day(s):
    try:
        return date.fromisoformat(s)
    except ValueError:
        return None


def money(s):
    return Decimal(s) if re.fullmatch(r"\d{1,12}(?:\.\d{1,2})?", s) else None


def check(f, digest, source, history):
    issues = {}
    vendor = norm(f["vendor"])
    number = reference(f["number"])
    issued, due = day(f["issued"]), day(f["due"])
    sub, tax, total = map(money, [f["subtotal"], f["tax"], f["total"]])
    if vendor not in {"alderco", "birchservices"}:
        issues["Supplier"] = "Supplier missing or outside the demo register."
    if not number or number in {
        "invoice",
        "invoiceno",
        "invoicenumber",
        "inv",
        "invno",
        "na",
        "none",
        "null",
        "unknown",
    }:
        issues["Invoice number"] = "Missing invoice number."
    if not issued or not due or due < issued or issued > date.today():
        issues["Dates"] = (
            "Check missing dates, future issue date or due date before issue."
        )
    if f["currency"] != "GBP":
        issues["Currency"] = "Only GBP invoices are supported."
    amount = Decimal(0)
    if not f["items"]:
        issues["Items"] = "No line items found."
    for i, row in enumerate(f["items"], 1):
        q, p, a = map(money, [row["qty"], row["price"], row["amount"]])
        if not row["description"] or not q or p is None or a is None or q * p != a:
            issues[f"Row {i}"] = (
                f"Row {i} is incomplete or quantity × price differs from amount."
            )
        amount += a or 0
    if amount != sub:
        issues["Subtotal"] = f"Items add to {amount:.2f}. Check subtotal."
    if None in (sub, tax, total) or not total:
        issues["Amounts"] = (
            "Enter non-negative amounts and a positive total with up to two decimal places."
        )
    elif sub + tax != total:
        issues["Total"] = (
            f"Subtotal plus VAT is {sub + tax:.2f}, printed total is {total:.2f}."
        )
    if not source.strip():
        issues["Scan"] = "No PDF text layer. Verify the scan manually."
    elif total:
        matches = re.findall(
            r"(?im)^\s*(?:grand\s+)?total(?:\s+(?:due|gbp))?\s*:?\s*£?\s*([\d,]+(?:\.\d{1,2})?)\s*$",
            source,
        )
        if len(matches) != 1 or money(matches[0].replace(",", "")) != total:
            issues["PDF"] = "Could not confirm a single matching total in the PDF text."
    for record in history:
        old = record["fields"]
        prior = day(old["issued"])
        if record["digest"] == digest:
            reason = "Identical file"
        elif vendor and vendor == norm(old["vendor"]):
            if number and number == reference(old["number"]):
                reason = "Same supplier and invoice number"
            elif (
                issued
                and prior
                and abs((issued - prior).days) <= 30
                and total
                and total == money(old["total"])
                and f["currency"] == old["currency"]
            ):
                reason = "Possible duplicate · same supplier and amount within 30 days"
            else:
                continue
        else:
            continue
        issues["Match " + str(record["id"])] = (
            f"{reason} · record #{record['id']} ({record['status']}, {old['number'] or 'no number'})."
        )
    if f["warnings"]:
        issues["AI"] = "Model flagged " + " / ".join(f["warnings"])
    return issues
