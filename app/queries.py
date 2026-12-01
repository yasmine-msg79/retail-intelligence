from sqlalchemy import text
import pandas as pd
from app.database import engine


def get_kpis():
    query = text("""
        SELECT
            ROUND(SUM(revenue)::numeric, 2) AS net_revenue,

            ROUND(SUM(
                CASE WHEN quantity > 0 THEN revenue ELSE 0 END
            )::numeric, 2) AS gross_revenue,

            ROUND(ABS(SUM(
                CASE WHEN quantity < 0 THEN revenue ELSE 0 END
            ))::numeric, 2) AS cancellation_value,

            COUNT(DISTINCT invoice) AS invoice_count,

            COUNT(DISTINCT customer_id) AS customer_count,

            SUM(CASE WHEN quantity > 0 THEN quantity ELSE 0 END)
                AS units_sold,

            ROUND(
    (
        ABS(SUM(CASE WHEN quantity < 0 THEN revenue ELSE 0 END))
        / NULLIF(
            SUM(CASE WHEN quantity > 0 THEN revenue ELSE 0 END),
            0
        ) * 100
    )::numeric,
    2
) AS cancellation_rate

        FROM sales
    """)

    with engine.connect() as conn:
        return conn.execute(query).mappings().one()

    with engine.connect() as conn:
        return conn.execute(query).mappings().one()
    

def get_monthly_revenue():
    query = text("""
        SELECT
            DATE_TRUNC('month', invoicedate) AS month,
            SUM(revenue) AS net_revenue,
            SUM(CASE WHEN quantity > 0 THEN revenue ELSE 0 END)
                AS gross_revenue,
            SUM(CASE WHEN quantity < 0 THEN revenue ELSE 0 END)
                AS cancellation_value
        FROM sales
        GROUP BY DATE_TRUNC('month', invoicedate)
        ORDER BY month
    """)

    with engine.connect() as conn:
        return pd.read_sql(query, conn)
    
    
def get_top_products():
    query = text("""
        SELECT
            stockcode,
            MODE() WITHIN GROUP (ORDER BY description_clean) AS description,
            SUM(revenue) AS revenue
        FROM sales
        WHERE quantity > 0
          AND LOWER(description) NOT LIKE '%postage%'
        GROUP BY stockcode
        ORDER BY revenue DESC
        LIMIT 10
    """)

    with engine.connect() as conn:
        return pd.read_sql(query, conn)


def get_country_revenue():
    query = text("""
        SELECT
            country,
            SUM(revenue) AS revenue
        FROM sales
        GROUP BY country
        ORDER BY revenue DESC
        LIMIT 10
    """)

    with engine.connect() as conn:
        return pd.read_sql(query, conn)


def get_top_customers():
    query = text("""
        SELECT
            customer_id,
            SUM(revenue) AS revenue
        FROM sales
        WHERE customer_id IS NOT NULL
          AND quantity > 0
          AND LOWER(description) NOT LIKE '%postage%'
        GROUP BY customer_id
        ORDER BY revenue DESC
        LIMIT 10
    """)

    with engine.connect() as conn:
        return pd.read_sql(query, conn)
    
def get_filter_options():
    query = text("""
        SELECT
            MIN(invoicedate)::date AS min_date,
            MAX(invoicedate)::date AS max_date
        FROM sales
    """)

    with engine.connect() as conn:
        dates = conn.execute(query).mappings().one()

        countries = conn.execute(text("""
            SELECT DISTINCT country
            FROM sales
            WHERE country IS NOT NULL
            ORDER BY country
        """)).scalars().all()

    return dates, countries

def get_filtered_sales(start_date, end_date, countries):
    query = text("""
        SELECT
            invoice,
            stockcode,
            description,
            description_clean,
            quantity,
            invoicedate,
            price,
            customer_id,
            country,
            revenue
        FROM sales
        WHERE invoicedate >= :start_date
          AND invoicedate < :end_date
          AND country IN :countries
    """).bindparams(
        __import__("sqlalchemy").bindparam(
            "countries", expanding=True
        )
    )

    with engine.connect() as conn:
        return pd.read_sql(
            query,
            conn,
            params={
                "start_date": start_date,
                "end_date": end_date,
                "countries": countries
            }
        )


