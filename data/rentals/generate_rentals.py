import csv
import random

random.seed(42)

client_ids = list(range(1, 501))
non_active_statuses = ["planned", "cancelled", "completed"]
clients_with_active = set()

with open("rentals_import.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["client_id", "status"])

    for i in range(1, 501):
        client_id = random.choice(client_ids)

        # Статус 'active' даём только примерно 15% строк и не чаще 1 раза на client_id
        if client_id not in clients_with_active and random.random() < 0.15:
            status = "active"
            clients_with_active.add(client_id)
        else:
            status = random.choice(non_active_statuses)

        writer.writerow([client_id, status])

print("Готово: создано 500 строк в rentals_import.csv")