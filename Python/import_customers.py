
import csv
import mysql.connector

# Connect to MySQL
connection = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Prem1706@",
    database="ShopSphere_Ecommerce_DB"
)

cursor = connection.cursor()

file_path = r"E:\Placement\HCL\Hackthon\H3\Data\cleaned_customers.csv"

query = """
INSERT INTO Customers
(customer_id, customer_name, email, mobile_number, city, registration_date)
VALUES (%s, %s, %s, %s, %s, %s)
"""

with open(file_path, "r", encoding="utf-8-sig", newline="") as file:
    reader = csv.reader(file)
    next(reader)  # Skip header

    records = []
    for row in reader:
        records.append(tuple(value if value != "" else None for value in row))

    cursor.executemany(query, records)

connection.commit()

print("Customers imported successfully!")
print("Total records inserted:", cursor.rowcount)

cursor.close()
connection.close()
