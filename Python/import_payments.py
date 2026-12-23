
import csv
import mysql.connector

connection = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Prem1706@",
    database="ShopSphere_Ecommerce_DB"
)

cursor = connection.cursor()

file_path = r"E:\Placement\HCL\Hackthon\H3\Data\cleaned_payments.csv"

query = """
INSERT INTO Payments
(payment_id, order_id, order_reference_raw, payment_date,
 payment_method, payment_amount, payment_status)
VALUES (%s, %s, %s, %s, %s, %s, %s)
"""

with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.reader(file)
    next(reader)

    records = []
    for row in reader:
        records.append(tuple(value if value != "" else None for value in row))

    cursor.executemany(query, records)

connection.commit()

print("Payments imported successfully!")
print("Total records inserted:", cursor.rowcount)

cursor.close()
connection.close()
