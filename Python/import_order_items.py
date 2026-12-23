
import csv
import mysql.connector

connection = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Prem1706@",
    database="ShopSphere_Ecommerce_DB"
)

cursor = connection.cursor()

file_path = r"E:\Placement\HCL\Hackthon\H3\Data\cleaned_order_items.csv"

query = """
INSERT INTO Order_Items
(order_item_id, order_id, product_id, quantity, unit_price, line_amount)
VALUES (%s, %s, %s, %s, %s, %s)
"""

with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.reader(file)
    next(reader)

    records = []
    for row in reader:
        records.append(tuple(value if value != "" else None for value in row))

    cursor.executemany(query, records)

connection.commit()

print("Order_Items imported successfully!")
print("Total records inserted:", cursor.rowcount)

cursor.close()
connection.close()
