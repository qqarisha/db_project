import csv
import random

random.seed(42)

first_names = [
    "Александр", "Дмитрий", "Максим", "Артём", "Иван", "Михаил", "Даниил", "Егор",
    "Анна", "Елена", "Мария", "София", "Анастасия", "Дарья", "Полина", "Виктория"
]
last_names = [
    "Иванов", "Смирнов", "Кузнецов", "Попов", "Васильев", "Соколов", "Михайлов",
    "Новиков", "Фёдоров", "Морозов", "Волков", "Алексеев", "Лебедев", "Семёнов"
]
patronymics = [
    "Александрович", "Дмитриевич", "Сергеевич", "Андреевич", "Николаевич",
    "Александровна", "Дмитриевна", "Сергеевна", "Андреевна", "Николаевна"
]

with open("clients_import.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["full_name", "phone", "email", "driver_license"])

    for i in range(1, 501):
        full_name = f"{random.choice(last_names)} {random.choice(first_names)} {random.choice(patronymics)}"
        phone = f"+79{random.randint(100000000, 999999999)}"
        # Уникальный email и водительское удостоверение
        email = f"client{i:04d}@example.com"
        driver_license = f"{random.randint(10, 99)}{random.randint(10, 99)}{i:06d}"
        writer.writerow([full_name, phone, email, driver_license])

print("Готово: создано 500 строк в clients_import.csv")