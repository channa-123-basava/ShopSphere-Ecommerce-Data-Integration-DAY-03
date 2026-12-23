
import csv
import mysql.connector

connection = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Prem1706@",
    database="ShopSphere_Ecommerce_DB"
)

cursor = connection.cursor()

file_path = r"E:\Placement\HCL\Hackthon\H3\Data\unified_orders.csv"

query = """
INSERT INTO Orders
(order_id, source_system, source_order_id, customer_id,
 product_id, order_date, quantity, unit_price,
 order_amount, order_status)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""

with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.reader(file)
    next(reader)

    records = []
    for row in reader:
        records.append(tuple(value if value != "" else None for value in row))

    cursor.executemany(query, records)

connection.commit()

print("Orders imported successfully!")
print("Total records inserted:", cursor.rowcount)

cursor.close()
connection.close()
