import argparse
import csv
import random
from datetime import date, timedelta
from pathlib import Path

from faker import Faker

OUT = Path(__file__).resolve().parent.parent / "data" / "synthetic"
START = date(2026, 1, 1)
DAYS = 330
VENDORS = 12
PER_VENDOR = 60
HEADER = ["Invoice No", "Supplier", "Bill Date", "Item", "Qty", "Rate", "Grand Total"]


def make_vendors(fake: Faker) -> list[dict]:
    names: set[str] = set()
    while len(names) < VENDORS:
        names.add(fake.company().replace(",", ""))
    vendors = []
    for name in sorted(names):
        letters = "".join(c for c in name if c.isalpha())
        vendors.append({
            "name": name,
            "prefix": letters[:3].upper(),
            "mu": random.uniform(4.0, 7.0),
            "products": [fake.word().capitalize() for _ in range(6)],
        })
    return vendors


def make_invoices(vendors: list[dict]) -> tuple[list[dict], list[dict]]:
    invoices, duplicates = [], []
    for v in vendors:
        for seq in range(1, PER_VENDOR + 1):
            when = START + timedelta(days=random.randrange(DAYS))
            items = [
                [random.choice(v["products"]), random.randint(1, 20), round(random.lognormvariate(v["mu"], 0.3), 2)]
                for _ in range(random.randint(1, 5))
            ]
            roll = random.random()
            kind, multiplier = None, None
            if roll < 0.03:
                kind = "amount_outlier"
                multiplier = round(random.uniform(1.5, 12), 2)
                line = random.choice(items)
                line[2] = round(line[2] * multiplier, 2)
            total = round(sum(q * p for _, q, p in items), 2)
            if 0.03 <= roll < 0.06:
                kind = "total_mismatch"
                total = round(total * random.uniform(1.05, 1.4), 2)
            inv = {"number": f"{v['prefix']}-{seq:05d}", "vendor": v["name"], "date": when,
                   "items": items, "total": total, "kind": kind, "multiplier": multiplier}
            invoices.append(inv)
            if 0.06 <= roll < 0.09:
                dup_date = when + timedelta(days=random.randint(3, 30))
                duplicates.append({**inv, "date": dup_date, "kind": "duplicate_number", "multiplier": None})
    return invoices, duplicates


def write_invoices(path: Path, invoices: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(HEADER)
        for inv in sorted(invoices, key=lambda i: (i["date"], i["number"])):
            for item, qty, price in inv["items"]:
                writer.writerow([inv["number"], inv["vendor"], inv["date"].strftime("%d/%m/%Y"),
                                 item, qty, f"{price:.2f}", f"{inv['total']:.2f}"])


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42)
    seed = parser.parse_args().seed
    random.seed(seed)
    Faker.seed(seed)
    vendors = make_vendors(Faker("en_IN"))
    invoices, duplicates = make_invoices(vendors)

    OUT.mkdir(parents=True, exist_ok=True)
    write_invoices(OUT / "invoices.csv", invoices)
    write_invoices(OUT / "invoices_duplicates.csv", duplicates)
    with (OUT / "ground_truth.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["vendor", "invoice_number", "invoice_date", "anomaly_type", "multiplier"])
        for inv in invoices + duplicates:
            if inv["kind"]:
                writer.writerow([inv["vendor"], inv["number"], inv["date"].isoformat(), inv["kind"], inv["multiplier"] or ""])

    labelled = [i for i in invoices + duplicates if i["kind"]]
    print(f"{len(invoices)} invoices, {len(duplicates)} duplicates, {len(labelled)} labelled anomalies -> {OUT}")


if __name__ == "__main__":
    main()