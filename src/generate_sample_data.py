"""Create a deterministic, fictional e-commerce order dataset for this project."""

from pathlib import Path
import random

import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "ecommerce_orders.csv"


def main() -> None:
    rng = random.Random(27)
    customers = [f"CUST-{i:04d}" for i in range(1, 181)]
    customer_regions = {c: rng.choice(["North", "South", "East", "West", "Central"]) for c in customers}
    # Some customers are intentionally less active to make the inactivity analysis useful.
    activity_weights = [2.5 if i < 30 else (0.55 if i < 70 else 1.0) for i in range(len(customers))]
    products = {
        "Electronics": [("Bluetooth Speaker", 49), ("Wireless Mouse", 24), ("Smart Watch", 89), ("Headphones", 62)],
        "Home": [("Desk Lamp", 35), ("Storage Basket", 19), ("Coffee Maker", 75), ("Throw Blanket", 42)],
        "Apparel": [("Hoodie", 48), ("T-shirt", 22), ("Running Shoes", 79), ("Backpack", 54)],
        "Beauty": [("Face Moisturizer", 28), ("Hair Dryer", 58), ("Skin Care Set", 46), ("Sunscreen", 17)],
    }
    dates = pd.date_range("2024-01-01", "2025-12-31", freq="D")
    rows = []
    order_number = 10001
    for _ in range(1450):
        customer = rng.choices(customers, weights=activity_weights, k=1)[0]
        date = rng.choice(dates)
        category = rng.choices(list(products), weights=[0.34, 0.27, 0.24, 0.15], k=1)[0]
        product, base_price = rng.choice(products[category])
        quantity = rng.choices([1, 2, 3, 4], weights=[0.68, 0.23, 0.07, 0.02], k=1)[0]
        # Seasonal uplift and modest random variation; all values remain fictional.
        seasonal = 1.15 if date.month in (11, 12) else 1.0
        price = round(base_price * seasonal * rng.uniform(0.88, 1.12), 2)
        rows.append({
            "OrderID": f"ORD-{order_number}", "OrderDate": date.strftime("%Y-%m-%d"),
            "CustomerID": customer, "Product": product, "Category": category,
            "Quantity": quantity, "UnitPrice": price, "Region": customer_regions[customer],
            "Channel": rng.choices(["Online", "Mobile App", "Marketplace"], weights=[0.48, 0.34, 0.18], k=1)[0],
        })
        order_number += 1
    OUT.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(rows).sort_values("OrderDate").to_csv(OUT, index=False)
    print(f"Created {len(rows):,} fictional order rows: {OUT}")


if __name__ == "__main__":
    main()
