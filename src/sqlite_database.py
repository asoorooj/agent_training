import sqlite3

DB_PATH = "./mock_business.db"

def initialize_database():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    # 1. Employees
    cursor.execute("""
                   CREATE TABLE IF NOT EXISTS employees (
                                                            employee_id INTEGER PRIMARY KEY,
                                                            first_name TEXT NOT NULL,
                                                            last_name TEXT NOT NULL,
                                                            department TEXT NOT NULL,
                                                            job_title TEXT NOT NULL,
                                                            salary REAL NOT NULL,
                                                            hire_date TEXT NOT NULL
                   )
                   """)

    # 2. Transactions
    cursor.execute("""
                   CREATE TABLE IF NOT EXISTS transactions (
                                                               transaction_id INTEGER PRIMARY KEY,
                                                               employee_id INTEGER NOT NULL,
                                                               transaction_date TEXT NOT NULL,
                                                               amount REAL NOT NULL,
                                                               payment_method TEXT NOT NULL,
                                                               status TEXT NOT NULL,
                                                               FOREIGN KEY (employee_id)
                       REFERENCES employees(employee_id)
                       )
                   """)

    # 3. Inventory
    cursor.execute("""
                   CREATE TABLE IF NOT EXISTS inventory (
                                                            product_id INTEGER PRIMARY KEY,
                                                            product_name TEXT NOT NULL,
                                                            category TEXT NOT NULL,
                                                            quantity INTEGER NOT NULL,
                                                            unit_price REAL NOT NULL,
                                                            supplier TEXT NOT NULL
                   )
                   """)

    # Seed employees
    cursor.executemany("""
                       INSERT OR IGNORE INTO employees VALUES (?, ?, ?, ?, ?, ?, ?)
                       """, [
                           (1, "John", "Smith", "Engineering", "Software Engineer", 95000, "2022-03-15"),
                           (2, "Sarah", "Johnson", "Sales", "Sales Manager", 85000, "2021-07-10"),
                           (3, "Michael", "Brown", "Engineering", "Data Engineer", 105000, "2020-11-20"),
                           (4, "Emily", "Davis", "Finance", "Financial Analyst", 78000, "2023-01-05"),
                           (5, "David", "Wilson", "Sales", "Sales Representative", 65000, "2022-09-12"),
                       ])

    # Seed transactions
    cursor.executemany("""
                       INSERT OR IGNORE INTO transactions VALUES (?, ?, ?, ?, ?, ?)
                       """, [
                           (101, 2, "2026-01-05", 1500, "Credit Card", "Completed"),
                           (102, 5, "2026-01-07", 850, "Cash", "Completed"),
                           (103, 2, "2026-01-10", 2200, "Credit Card", "Completed"),
                           (104, 5, "2026-01-12", 450, "Debit Card", "Pending"),
                           (105, 1, "2026-01-15", 3200, "Credit Card", "Completed"),
                           (106, 3, "2026-01-18", 1750, "Cash", "Refunded"),
                           (107, 2, "2026-02-01", 3100, "Credit Card", "Completed"),
                       ])

    # Seed inventory
    cursor.executemany("""
                       INSERT OR IGNORE INTO inventory VALUES (?, ?, ?, ?, ?, ?)
                       """, [
                           (201, "Laptop", "Electronics", 25, 1200, "TechSupply"),
                           (202, "Keyboard", "Electronics", 100, 75, "PeripheralPro"),
                           (203, "Office Chair", "Furniture", 15, 250, "OfficeWorld"),
                           (204, "Monitor", "Electronics", 40, 350, "TechSupply"),
                           (205, "Desk", "Furniture", 10, 450, "OfficeWorld"),
                           (206, "Mouse", "Electronics", 80, 35, "PeripheralPro"),
                       ])

    conn.commit()
    conn.close()


def get_database_schema(db_path: str) -> str:

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    schema = []

    # Retrieve all user-defined tables
    cursor.execute("""
                   SELECT name, sql
                   FROM sqlite_master
                   WHERE type = 'table'
                     AND name NOT LIKE 'sqlite_%'
                   ORDER BY name;
                   """)

    tables = cursor.fetchall()

    for table_name, create_statement in tables:

        schema.append(f"\nTABLE: {table_name}")

        # Retrieve column information
        cursor.execute(f'PRAGMA table_info("{table_name}")')

        columns = cursor.fetchall()

        for column in columns:

            cid, name, data_type, not_null, default, pk = column

            column_info = (
                f"  - {name} ({data_type})"
            )

            if pk:
                column_info += " PRIMARY KEY"

            if not_null:
                column_info += " NOT NULL"

            if default is not None:
                column_info += f" DEFAULT {default}"

            schema.append(column_info)

        # Retrieve foreign key relationships
        cursor.execute(
            f'PRAGMA foreign_key_list("{table_name}")'
        )

        foreign_keys = cursor.fetchall()

        for fk in foreign_keys:

            fk_id, seq, ref_table, from_col, to_col, *_ = fk

            schema.append(
                f"  FOREIGN KEY: {from_col} "
                f"REFERENCES {ref_table}({to_col})"
            )

    conn.close()

    return "\n".join(schema)