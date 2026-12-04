import sqlite3
from typing import Any, Dict, List
from pydantic import BaseModel, Field
import time
from sqlite_database import get_database_schema, DB_PATH


# 1 Sandboxed Tool Suite Formulation
class SQLiteQueryInput(BaseModel):
    query: str = Field(
        ...,
        description=(
                "A read-only SQL SELECT query to execute against "
                "the local SQLite database. This is the schema: "
                + get_database_schema(DB_PATH) +
                "Supports SELECT, JOIN, WHERE, GROUP BY, "
                "ORDER BY, and aggregate functions. "
                "Only SELECT queries are permitted."
        )
    )

def sqlite_query_engine(query: str) -> List[Dict[str, Any]]:
    ALLOWED_TABLES = {
        "employees",
        "transactions",
        "inventory"
    }
    # 1. Validate tool input

    if not query.strip():
        raise ValueError("SQL query cannot be empty.")

    conn = sqlite3.connect(DB_PATH)

    # Return rows as dictionaries
    conn.row_factory = sqlite3.Row

    try:
        # 2. Enable read-only query execution
        conn.execute("PRAGMA query_only = ON")

        # 3. SQL authorization rules
        def authorize(action, arg1, arg2, database, source):

            # Only allow reads from our three mock tables
            if action == sqlite3.SQLITE_READ:
                if arg1 not in ALLOWED_TABLES:
                    return sqlite3.SQLITE_DENY

            # Reject all database modifications
            forbidden_actions = {
                sqlite3.SQLITE_INSERT,
                sqlite3.SQLITE_UPDATE,
                sqlite3.SQLITE_DELETE,
                sqlite3.SQLITE_CREATE_INDEX,
                sqlite3.SQLITE_CREATE_TABLE,
                sqlite3.SQLITE_CREATE_TRIGGER,
                sqlite3.SQLITE_CREATE_VIEW,
                sqlite3.SQLITE_DROP_INDEX,
                sqlite3.SQLITE_DROP_TABLE,
                sqlite3.SQLITE_DROP_TRIGGER,
                sqlite3.SQLITE_DROP_VIEW,
                sqlite3.SQLITE_ALTER_TABLE,
                sqlite3.SQLITE_ATTACH,
                sqlite3.SQLITE_DETACH,
                sqlite3.SQLITE_TRANSACTION,
                sqlite3.SQLITE_SAVEPOINT,
                sqlite3.SQLITE_PRAGMA
            }

            if action in forbidden_actions:
                return sqlite3.SQLITE_DENY

            return sqlite3.SQLITE_OK

        conn.set_authorizer(authorize)

        # 4. Limit query execution time
        start_time = time.monotonic()

        def query_timeout():
            return int(time.monotonic() - start_time > 2)

        conn.set_progress_handler(query_timeout, 1000)

        # 5. Execute SQL
        cursor = conn.execute(query)

        # Ensure the statement is a SELECT
        if cursor.description is None:
            raise ValueError("Only SELECT queries are permitted.")

        # 6. Convert rows into dictionaries
        results = [
            dict(row)
            for row in cursor.fetchmany(500)
        ]

        return results

    except sqlite3.Error as e:
        raise ValueError(f"SQL execution error: {e}")

    finally:
        conn.close()