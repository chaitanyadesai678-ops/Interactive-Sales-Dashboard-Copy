
import streamlit as st
import pandas as pd
import plotly.express as px

# ---------------------------------
# PAGE CONFIGURATION
# ---------------------------------

st.set_page_config(
    page_title="Indian Retail Sales Dashboard",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Indian Retail Sales Dashboard")
st.write("Interactive analysis of sales, profit, products and regions.")

# ---------------------------------
# LOAD DATASET
# ---------------------------------

@st.cache_data
def load_data():
    df = pd.read_csv("store_sales_india.csv")
    df.columns = df.columns.str.strip()
    return df

df = load_data()
# Rename dataset columns
df.rename(columns={
    "sales_inr": "Sales",
    "profit_inr": "Profit",
    "quantity": "Quantity",
    "order_date": "Order Date",
    "region": "Region",
    "category": "Category"
}, inplace=True)

# Match column names even if capitalization or spaces differ
def find_column(possible_names):
    normalized = {
        str(col).lower().replace("_", "").replace(" ", ""): col
        for col in df.columns
    }

    for name in possible_names:
        key = name.lower().replace("_", "").replace(" ", "")
        if key in normalized:
            return normalized[key]

    return None

date_col = find_column(["order_date", "date", "sales_date"])
state_col = find_column(["state", "region", "province"])
category_col = find_column(["category", "product_category"])
sales_col = find_column(["sales", "total_sales", "revenue", "amount"])
profit_col = find_column(["profit", "total_profit"])
order_col = find_column(["order_id", "orderid"])
customer_col = find_column(["customer_id", "customer_name", "customer"])

quantity_col = find_column(["quantity", "qty"])
price_col = find_column(["unit_price", "price"])

# Calculate sales if there is no sales column
if sales_col is None and quantity_col and price_col:
    df["_calculated_sales"] = (
        pd.to_numeric(df[quantity_col], errors="coerce") *
        pd.to_numeric(df[price_col], errors="coerce")
    )
    sales_col = "_calculated_sales"

if sales_col is None:
    st.error("Sales column not found. Check your CSV column names.")
    st.write("Available columns:", df.columns.tolist())
    st.stop()

df[sales_col] = pd.to_numeric(df[sales_col], errors="coerce").fillna(0)

if profit_col:
    df[profit_col] = pd.to_numeric(
        df[profit_col], errors="coerce"
    )

if date_col:
    df[date_col] = pd.to_datetime(
        df[date_col], errors="coerce", dayfirst=True
    )

# ---------------------------------
# SIDEBAR FILTERS
# ---------------------------------

st.sidebar.header("Dashboard Filters")

filtered_df = df.copy()

if date_col and df[date_col].notna().any():

    min_date = df[date_col].min().date()
    max_date = df[date_col].max().date()

    selected_dates = st.sidebar.date_input(
        "Select Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date
    )

    if isinstance(selected_dates, (tuple, list)):
        if len(selected_dates) == 2:
            start_date, end_date = selected_dates

            filtered_df = filtered_df[
                (filtered_df[date_col].dt.date >= start_date) &
                (filtered_df[date_col].dt.date <= end_date)
            ]

if state_col:
    states = sorted(
        filtered_df[state_col].dropna().astype(str).unique()
    )

    selected_states = st.sidebar.multiselect(
        "Select State / Region",
        states,
        default=states
    )

    filtered_df = filtered_df[
        filtered_df[state_col].astype(str).isin(selected_states)
    ]

# ---------------------------------
# KPI CALCULATIONS
# ---------------------------------

total_sales = filtered_df[sales_col].sum()

total_profit = (
    filtered_df[profit_col].sum()
    if profit_col else None
)

total_orders = (
    filtered_df[order_col].nunique()
    if order_col else len(filtered_df)
)

total_customers = (
    filtered_df[customer_col].nunique()
    if customer_col else None
)

average_order_value = (
    total_sales / total_orders if total_orders else 0
)

# ---------------------------------
# DISPLAY KPI CARDS
# ---------------------------------

st.subheader("Business Performance Overview")

k1, k2, k3, k4, k5 = st.columns(5)

k1.metric("Total Sales", f"₹{total_sales:,.2f}")

k2.metric(
    "Total Profit",
    f"₹{total_profit:,.2f}" if total_profit is not None
    else "Not available"
)

k3.metric("Total Orders", f"{total_orders:,}")

k4.metric(
    "Total Customers",
    f"{total_customers:,}" if total_customers is not None
    else "Not available"
)

k5.metric("Average Order Value", f"₹{average_order_value:,.2f}")

st.divider()

# ---------------------------------
# CHART 1: MONTHLY SALES TREND
# ---------------------------------

st.subheader("1. Monthly Sales Trend")

if date_col and filtered_df[date_col].notna().any():

    monthly = filtered_df.dropna(subset=[date_col]).copy()

    monthly["Month"] = (
        monthly[date_col].dt.to_period("M").astype(str)
    )

    monthly_sales = (
        monthly.groupby("Month")[sales_col]
        .sum().reset_index()
    )

    fig1 = px.line(
        monthly_sales,
        x="Month",
        y=sales_col,
        markers=True,
        title="Monthly Sales Performance",
        labels={sales_col: "Sales (₹)", "Month": "Month"}
    )

    st.plotly_chart(fig1, use_container_width=True)
else:
    st.info("Date column is not available.")

# ---------------------------------
# CHART 2: CATEGORY SALES
# ---------------------------------

st.subheader("2. Sales by Product Category")

if category_col:

    category_sales = (
        filtered_df.groupby(category_col)[sales_col]
        .sum().reset_index()
        .sort_values(sales_col, ascending=False)
    )

    fig2 = px.bar(
        category_sales,
        x=category_col,
        y=sales_col,
        color=category_col,
        title="Which Product Categories Generate More Sales?",
        labels={sales_col: "Sales (₹)"}
    )

    st.plotly_chart(fig2, use_container_width=True)
else:
    st.info("Category column is not available.")

# ---------------------------------
# CHART 3: STATE-WISE SALES
# ---------------------------------

st.subheader("3. State-wise Sales Analysis")

if state_col:

    state_sales = (
        filtered_df.groupby(state_col)[sales_col]
        .sum().reset_index()
        .sort_values(sales_col, ascending=False)
    )

    fig3 = px.bar(
        state_sales,
        x=state_col,
        y=sales_col,
        color=sales_col,
        title="Which States Contribute the Most Sales?",
        labels={sales_col: "Sales (₹)"}
    )

    st.plotly_chart(fig3, use_container_width=True)
else:
    st.info("State column is not available.")

# ---------------------------------
# CHART 4: PROFIT BY CATEGORY
# ---------------------------------

st.subheader("4. Profit by Product Category")

if profit_col and category_col:

    profit_category = (
        filtered_df.groupby(category_col)[profit_col]
        .sum().reset_index()
    )

    fig4 = px.bar(
        profit_category,
        x=category_col,
        y=profit_col,
        color=profit_col,
        title="Which Categories Generate the Most Profit?",
        labels={profit_col: "Profit (₹)"}
    )

    st.plotly_chart(fig4, use_container_width=True)
else:
    st.info("Profit or category data is not available.")

# ---------------------------------
# DATA TABLE
# ---------------------------------

st.subheader("Filtered Sales Records")

st.dataframe(
    filtered_df,
    use_container_width=True
)

st.caption(
    f"Showing {len(filtered_df):,} records "
    f"out of {len(df):,} original records."
)

st.success("Interactive Sales Dashboard Loaded Successfully!")
