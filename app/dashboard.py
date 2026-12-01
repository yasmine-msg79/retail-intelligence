import streamlit as st
import pandas as pd
import plotly.express as px

from datetime import timedelta

from app.queries import (
    get_filter_options,
    get_filtered_sales
)


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Retail Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.title("📊 Retail Intelligence")
st.caption("Retail sales performance, product insights, and customer analytics")


# --------------------------------------------------
# SIDEBAR FILTERS
# --------------------------------------------------

dates, available_countries = get_filter_options()

st.sidebar.title("Dashboard Filters")

st.sidebar.subheader("Time Period")

date_range = st.sidebar.date_input(
    "Select date range",
    value=(dates["min_date"], dates["max_date"]),
    min_value=dates["min_date"],
    max_value=dates["max_date"]
)

st.sidebar.subheader("Geography")

selected_countries = st.sidebar.multiselect(
    "Select countries",
    options=available_countries,
    default=available_countries
)

if len(date_range) != 2 or not selected_countries:
    st.warning("Please select a valid date range and at least one country.")
    st.stop()

start_date, end_date = date_range

filtered_sales = get_filtered_sales(
    start_date,
    end_date + timedelta(days=1),
    selected_countries
)

if filtered_sales.empty:
    st.warning("No transactions found for the selected filters.")
    st.stop()


# --------------------------------------------------
# DATA PREPARATION
# --------------------------------------------------

filtered_sales["invoicedate"] = pd.to_datetime(
    filtered_sales["invoicedate"]
)

filtered_sales["gross_revenue"] = filtered_sales["revenue"].where(
    filtered_sales["quantity"] > 0, 0
)

filtered_sales["cancellation_value"] = filtered_sales["revenue"].abs().where(
    filtered_sales["quantity"] < 0, 0
)

filtered_sales["units_sold"] = filtered_sales["quantity"].where(
    filtered_sales["quantity"] > 0, 0
)


# --------------------------------------------------
# KPI CALCULATIONS
# --------------------------------------------------

net_revenue = filtered_sales["revenue"].sum()

gross_revenue = filtered_sales["gross_revenue"].sum()

cancellation_value = filtered_sales["cancellation_value"].sum()

invoice_count = filtered_sales["invoice"].nunique()

customer_count = filtered_sales["customer_id"].nunique()

units_sold = filtered_sales["units_sold"].sum()

cancellation_rate = (
    cancellation_value / gross_revenue * 100
    if gross_revenue else 0
)


# --------------------------------------------------
# KPI OVERVIEW
# --------------------------------------------------

st.divider()
st.subheader("Business Overview")

st.caption(
    f"Showing results from {start_date} to {end_date} "
    f"across {len(selected_countries)} selected countries."
)

col1, col2, col3 = st.columns(3)

col1.metric(
    "Net Revenue",
    f"£{net_revenue:,.0f}"
)

col2.metric(
    "Gross Revenue",
    f"£{gross_revenue:,.0f}"
)

col3.metric(
    "Total Invoices",
    f"{invoice_count:,}"
)

col4, col5, col6 = st.columns(3)

col4.metric(
    "Identified Customers",
    f"{customer_count:,}"
)

col5.metric(
    "Units Sold",
    f"{units_sold:,.0f}"
)

col6.metric(
    "Cancellation Rate",
    f"{cancellation_rate:.2f}%"
)

st.caption(
    f"Cancellation value: £{cancellation_value:,.2f} "
    "| Cancellation rate is value-based."
)


# --------------------------------------------------
# MONTHLY REVENUE ANALYSIS
# --------------------------------------------------

st.divider()
st.subheader("Revenue Analysis")

monthly_data = (
    filtered_sales
    .assign(month=filtered_sales["invoicedate"].dt.to_period("M"))
    .groupby("month")
    .agg(
        net_revenue=("revenue", "sum"),
        gross_revenue=("gross_revenue", "sum"),
        cancellation_value=("cancellation_value", "sum")
    )
    .reset_index()
)

monthly_data["month"] = monthly_data["month"].dt.to_timestamp()

fig_revenue = px.line(
    monthly_data,
    x="month",
    y=["gross_revenue", "net_revenue"],
    markers=True,
    title="Monthly Gross vs Net Revenue",
    labels={
        "month": "Month",
        "value": "Revenue (£)",
        "variable": "Revenue Type"
    },
    color_discrete_sequence=["#3498DB", "#2ECC71"]
)

fig_revenue.update_layout(
    hovermode="x unified",
    legend_title_text="",
    yaxis_tickprefix="£",
    yaxis_tickformat=",.0f",
    margin=dict(t=60, b=20)
)

st.plotly_chart(fig_revenue, use_container_width=True)


# Cancellation analysis

fig_cancellations = px.bar(
    monthly_data,
    x="month",
    y="cancellation_value",
    title="Monthly Cancellation Value",
    labels={
        "month": "Month",
        "cancellation_value": "Cancellation Value (£)"
    }
)

fig_cancellations.update_layout(
    yaxis_tickprefix="£",
    yaxis_tickformat=",.0f",
    margin=dict(t=60, b=20)
)

st.plotly_chart(fig_cancellations, use_container_width=True)


# --------------------------------------------------
# PRODUCT PERFORMANCE
# --------------------------------------------------

st.divider()
st.subheader("Product Performance")

product_data = filtered_sales[
    (filtered_sales["quantity"] > 0)
    & (filtered_sales["description"].notna())
    & (
        ~filtered_sales["description"]
        .str.lower()
        .str.contains("postage", na=False)
    )
]

products = (
    product_data
    .groupby("stockcode", as_index=False)
    .agg(
        description=("description_clean", "first"),
        revenue=("revenue", "sum"),
        quantity=("quantity", "sum")
    )
)

top_products = products.nlargest(10, "revenue").sort_values("revenue")

fig_products = px.bar(
    top_products,
    x="revenue",
    y="description",
    orientation="h",
    title="Top 10 Products by Revenue",
    labels={
        "revenue": "Revenue (£)",
        "description": "Product"
    },
    hover_data=["quantity"],
    color="revenue",
    color_continuous_scale="Blues"
)

fig_products.update_layout(
    yaxis_title="",
    xaxis_tickprefix="£",
    xaxis_tickformat=",.0f",
    coloraxis_showscale=False
)

st.plotly_chart(fig_products, use_container_width=True)

top_products_quantity = products.nlargest(10, "quantity").sort_values("quantity")

fig_product_quantity = px.bar(
    top_products_quantity,
    x="quantity",
    y="description",
    orientation="h",
    title="Top 10 Products by Quantity Sold",
    labels={
        "quantity": "Units Sold",
        "description": "Product"
    },
    hover_data=["revenue"],
    color="quantity",
    color_continuous_scale="Blues"
)

fig_product_quantity.update_layout(
    yaxis_title="",
    xaxis_tickformat=",.0f",
    coloraxis_showscale=False
)

st.plotly_chart(fig_product_quantity, use_container_width=True)
# --------------------------------------------------
# COUNTRY PERFORMANCE
# --------------------------------------------------

st.divider()
st.subheader("Geographical Performance")

countries = (
    filtered_sales
    .groupby("country", as_index=False)
    .agg(
        revenue=("revenue", "sum"),
        invoice_count=("invoice", "nunique")
    )
)

top_countries = countries.nlargest(10, "revenue").sort_values("revenue")

fig_countries = px.bar(
    top_countries,
    x="revenue",
    y="country",
    orientation="h",
    title="Top 10 Countries by Net Revenue",
    labels={
        "revenue": "Net Revenue (£)",
        "country": "Country"
    },
    hover_data=["invoice_count"],
    color="revenue",
    color_continuous_scale="Teal"
)

fig_countries.update_layout(
    yaxis_title="",
    xaxis_tickprefix="£",
    xaxis_tickformat=",.0f",
    coloraxis_showscale=False
)

st.plotly_chart(fig_countries, use_container_width=True)


# --------------------------------------------------
# CUSTOMER PERFORMANCE
# --------------------------------------------------

st.divider()
st.subheader("Customer Performance")

customer_data = filtered_sales[
    (filtered_sales["customer_id"].notna())
    & (filtered_sales["quantity"] > 0)
    & (
        ~filtered_sales["description"]
        .str.lower()
        .str.contains("postage", na=False)
    )
]

customers = (
    customer_data
    .groupby("customer_id", as_index=False)
    .agg(
        revenue=("revenue", "sum"),
        invoice_count=("invoice", "nunique")
    )
)

top_customers = customers.nlargest(10, "revenue").sort_values("revenue")

fig_customers = px.bar(
    top_customers,
    x="revenue",
    y="customer_id",
    orientation="h",
    title="Top 10 Customers by Revenue",
    labels={
        "revenue": "Revenue (£)",
        "customer_id": "Customer ID"
    },
    hover_data=["invoice_count"],
    color="revenue",
    color_continuous_scale="Purples"
)

fig_customers.update_layout(
    yaxis_title="Customer ID",
    xaxis_tickprefix="£",
    xaxis_tickformat=",.0f",
    coloraxis_showscale=False
)

st.plotly_chart(fig_customers, use_container_width=True)


# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.caption(
    "Retail Intelligence | Sales analytics based on the cleaned "
    "Online Retail II dataset."
)