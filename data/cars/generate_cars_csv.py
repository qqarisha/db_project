import csv
import random

random.seed(42)

model_ids = list(range(1, 25))
statuses = ["returned", "not_returned"]

with open("cars_import_example.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["model_id", "registration_number", "year", "daily_price", "status"])

    for i in range(1, 1051):
        model_id = random.choice(model_ids)
        reg_number = f"M{i:04d}AA77"
        year = random.randint(2005, 2026)
        daily_price = f"{random.randint(1500, 9000)}.{random.choice(['00', '50'])}"
        status = random.choice(statuses)
        writer.writerow([model_id, reg_number, year, daily_price, status])

print("Готово: создано 1050 строк в cars_import_example.csv")