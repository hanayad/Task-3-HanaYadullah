import sqlite3
import sys
from pathlib import Path

import pandas as pd


def print_section(title: str) -> None:
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def pick_dataset_file(datasets_dir: Path) -> Path:
    supported_patterns = ("*.xlsx", "*.xls", "*.csv")
    files = []
    for pattern in supported_patterns:
        files.extend(datasets_dir.glob(pattern))

    if not files:
        raise FileNotFoundError(
            f"No supported dataset file found in: {datasets_dir}\n"
            "Supported formats: .xlsx, .xls, .csv"
        )

    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return files[0]


def load_dataset(file_path: Path) -> pd.DataFrame:
    if file_path.suffix.lower() == ".csv":
        return pd.read_csv(file_path)
    return pd.read_excel(file_path)


def run_query(conn: sqlite3.Connection, title: str, query: str) -> pd.DataFrame:
    print_section(title)
    print("SQL Query:")
    print(query.strip())
    print("\nResult:")
    result = pd.read_sql_query(query, conn)
    print(result.to_string(index=False))
    return result


def main() -> None:
    internship_dir = Path(r"C:\Users\Hana\OneDrive\Desktop\internship")
    datasets_dir = internship_dir / "datasets"

    print_section("Task 3 - SQL Query Analysis Script Started")
    print(f"Working folder: {internship_dir}")
    print(f"Datasets folder: {datasets_dir}")

    if not datasets_dir.exists():
        raise FileNotFoundError(f"Datasets directory not found: {datasets_dir}")

    dataset_file = pick_dataset_file(datasets_dir)
    print(f"Selected dataset file: {dataset_file.name}")

    df = load_dataset(dataset_file)

    print_section("Dataset Loaded into SQLite")
    print(f"Rows: {df.shape[0]}, Columns: {df.shape[1]}")
    print("Columns:", df.columns.tolist())

    conn = sqlite3.connect(":memory:")
    df.to_sql("orders", conn, index=False, if_exists="replace")

    # 1) Basic SELECT
    run_query(
        conn,
        "Query 1 - Basic SELECT (first 10 rows)",
        """
        SELECT OrderID, Date, Product, Quantity, UnitPrice, TotalPrice
        FROM orders
        LIMIT 10;
        """,
    )

    # 2) SELECT with WHERE
    run_query(
        conn,
        "Query 2 - SELECT with WHERE (Delivered orders above 2000)",
        """
        SELECT OrderID, Product, OrderStatus, TotalPrice
        FROM orders
        WHERE OrderStatus = 'Delivered'
          AND TotalPrice > 2000
        ORDER BY TotalPrice DESC
        LIMIT 10;
        """,
    )

    # 3) ORDER BY
    run_query(
        conn,
        "Query 3 - SELECT with ORDER BY (highest total prices)",
        """
        SELECT OrderID, Product, TotalPrice
        FROM orders
        ORDER BY TotalPrice DESC
        LIMIT 10;
        """,
    )

    # 4) GROUP BY with COUNT
    run_query(
        conn,
        "Query 4 - GROUP BY with COUNT (orders by product)",
        """
        SELECT Product,
               COUNT(*) AS OrderCount
        FROM orders
        GROUP BY Product
        ORDER BY OrderCount DESC;
        """,
    )

    # 5) GROUP BY with SUM
    run_query(
        conn,
        "Query 5 - GROUP BY with SUM (total revenue by referral source)",
        """
        SELECT ReferralSource,
               SUM(TotalPrice) AS TotalRevenue
        FROM orders
        GROUP BY ReferralSource
        ORDER BY TotalRevenue DESC;
        """,
    )

    # 6) GROUP BY with AVG
    run_query(
        conn,
        "Query 6 - GROUP BY with AVG (average order value by payment method)",
        """
        SELECT PaymentMethod,
               AVG(TotalPrice) AS AvgOrderValue,
               COUNT(*) AS OrderCount
        FROM orders
        GROUP BY PaymentMethod
        ORDER BY AvgOrderValue DESC;
        """,
    )

    # 7) Combined WHERE + GROUP BY + aggregations
    run_query(
        conn,
        "Query 7 - WHERE + GROUP BY + Aggregations (2024 monthly summary)",
        """
        SELECT strftime('%Y-%m', Date) AS YearMonth,
               COUNT(*) AS OrderCount,
               SUM(TotalPrice) AS TotalRevenue,
               AVG(TotalPrice) AS AvgOrderValue
        FROM orders
        WHERE Date >= '2024-01-01'
          AND Date < '2025-01-01'
        GROUP BY YearMonth
        ORDER BY YearMonth;
        """,
    )

    # 8) HAVING-style filter using subquery pattern
    run_query(
        conn,
        "Query 8 - GROUP BY with filter (products with avg price > 1000)",
        """
        SELECT Product,
               COUNT(*) AS OrderCount,
               AVG(TotalPrice) AS AvgTotalPrice
        FROM orders
        GROUP BY Product
        HAVING AVG(TotalPrice) > 1000
        ORDER BY AvgTotalPrice DESC;
        """,
    )

    # Key insights summary
    print_section("Key SQL Insights Summary")

    top_product = pd.read_sql_query(
        """
        SELECT Product, COUNT(*) AS OrderCount
        FROM orders
        GROUP BY Product
        ORDER BY OrderCount DESC
        LIMIT 1;
        """,
        conn,
    )
    top_source = pd.read_sql_query(
        """
        SELECT ReferralSource, SUM(TotalPrice) AS TotalRevenue
        FROM orders
        GROUP BY ReferralSource
        ORDER BY TotalRevenue DESC
        LIMIT 1;
        """,
        conn,
    )
    overall = pd.read_sql_query(
        """
        SELECT COUNT(*) AS TotalOrders,
               SUM(TotalPrice) AS TotalRevenue,
               AVG(TotalPrice) AS AvgOrderValue
        FROM orders;
        """,
        conn,
    )

    print(
        f"1. Most ordered product: {top_product.iloc[0]['Product']} "
        f"({int(top_product.iloc[0]['OrderCount'])} orders)."
    )
    print(
        f"2. Top revenue referral source: {top_source.iloc[0]['ReferralSource']} "
        f"(revenue = {top_source.iloc[0]['TotalRevenue']:.2f})."
    )
    print(
        f"3. Overall: {int(overall.iloc[0]['TotalOrders'])} orders, "
        f"total revenue = {overall.iloc[0]['TotalRevenue']:.2f}, "
        f"average order value = {overall.iloc[0]['AvgOrderValue']:.2f}."
    )

    report_file = internship_dir / "task3_sql_report.txt"
    with report_file.open("w", encoding="utf-8") as file:
        file.write("Task 3 - SQL Analysis Report\n")
        file.write("=" * 50 + "\n\n")
        file.write(
            f"Most ordered product: {top_product.iloc[0]['Product']} "
            f"({int(top_product.iloc[0]['OrderCount'])} orders)\n"
        )
        file.write(
            f"Top revenue referral source: {top_source.iloc[0]['ReferralSource']} "
            f"(revenue = {top_source.iloc[0]['TotalRevenue']:.2f})\n"
        )
        file.write(
            f"Total orders: {int(overall.iloc[0]['TotalOrders'])}, "
            f"total revenue: {overall.iloc[0]['TotalRevenue']:.2f}, "
            f"avg order value: {overall.iloc[0]['AvgOrderValue']:.2f}\n"
        )

    conn.close()

    print_section("SQL Analysis Completed Successfully")
    print(f"Report saved to: {report_file}")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        print("\nERROR: SQL analysis failed.")
        print(f"Reason: {exc}")
        sys.exit(1)
