
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

# --------------------------------------------------
# 1. PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Zippto Night Owl",
    page_icon="🦉",
    layout="wide"
)

st.title("🦉 Zippto Night Owl | Night Delivery Economics")
st.caption("Late-night order profitability analysis")


# --------------------------------------------------
# 2. LOAD PROCESSED DATA
# --------------------------------------------------

BASE_PATH = Path(__file__).resolve().parents[1]
DATA_PATH = BASE_PATH / "data" / "processed"

ORDERS_FILE = DATA_PATH / "orders_cleaned.csv"
EXPERIMENT_FILE = DATA_PATH / "experiment_assignment.csv"
EXPERIMENT_METRICS_FILE = DATA_PATH / "experiment_customer_metrics.csv"

if not ORDERS_FILE.exists():
    st.error(f"Orders file not found: {ORDERS_FILE}")
    st.stop()

@st.cache_data
def load_orders(file_path):
    data = pd.read_csv(file_path)

    required_columns = [
        "order_id",
        "customer_id",
        "city",
        "created_at_ist",
        "status",
        "gmv",
        "contribution_margin"
    ]

    missing = [
        col for col in required_columns
        if col not in data.columns
    ]

    if missing:
        raise ValueError(
            f"Missing required columns in orders_cleaned.csv: {missing}"
        )

    data["created_at_ist"] = pd.to_datetime(
        data["created_at_ist"],
        errors="coerce"
    )

    # Derive week and hour from IST timestamp
    data["week"] = data["created_at_ist"].dt.strftime("%G-W%V")

    data["hour"] = data["created_at_ist"].dt.hour

    # Create hour bands safely
    data["hour_band"] = data["created_at_ist"].dt.strftime(
        "%H:00–%H:59"
    )

    # Numeric columns
    numeric_columns = [
        "gmv",
        "discount",
        "delivery_fee",
        "net_revenue",
        "rider_cost",
        "packaging_cost",
        "store_cost",
        "contribution_margin",
        "delivered_minutes",
        "promised_minutes"
    ]

    for col in numeric_columns:
        if col in data.columns:
            data[col] = pd.to_numeric(
                data[col],
                errors="coerce"
            )

    return data


try:
    df = load_orders(ORDERS_FILE)
except Exception as error:
    st.error(f"Could not load orders data: {error}")
    st.stop()


# --------------------------------------------------
# 3. LOAD EXPERIMENT ASSIGNMENT
# --------------------------------------------------

if EXPERIMENT_FILE.exists():
    try:
        exp = pd.read_csv(EXPERIMENT_FILE)

        required_exp_columns = [
            "customer_id",
            "experiment_group"
        ]

        if all(col in exp.columns for col in required_exp_columns):

            # Keep one assignment per customer
            exp = exp[
                ["customer_id", "experiment_group"]
            ].drop_duplicates(subset="customer_id")

            # Avoid duplicate experiment_group columns
            if "experiment_group" in df.columns:
                df = df.drop(columns=["experiment_group"])

            df = df.merge(
                exp,
                on="customer_id",
                how="left",
                validate="many_to_one"
            )

        else:
            st.warning(
                "Experiment assignment file is missing required columns."
            )
            df["experiment_group"] = "Unknown"

    except Exception as error:
        st.warning(f"Could not load experiment assignments: {error}")
        df["experiment_group"] = "Unknown"

else:
    st.warning("Experiment assignment file not found.")
    df["experiment_group"] = "Unknown"


# --------------------------------------------------
# 4. FILTERS
# --------------------------------------------------

st.subheader("Dashboard Filters")

groups = st.columns(5)

cities = ["All"] + sorted(
    df["city"].dropna().astype(str).unique().tolist()
)

hours = ["All"] + sorted(
    df["hour_band"].dropna().astype(str).unique().tolist()
)

weeks = ["All"] + sorted(
    df["week"].dropna().astype(str).unique().tolist()
)

statuses = [
    "Delivered + refunds",
    "Delivered only",
    "All statuses"
]

experiment_groups = ["All"] + sorted(
    df["experiment_group"].dropna().astype(str).unique().tolist()
)

city = groups[0].selectbox("City", cities)
hour = groups[1].selectbox("Hour band", hours)
week = groups[2].selectbox("Week", weeks)
status = groups[3].selectbox("Order status", statuses)
experiment_group = groups[4].selectbox(
    "Experiment group",
    experiment_groups
)


# --------------------------------------------------
# 5. APPLY FILTERS
# --------------------------------------------------

f = df.copy()

if city != "All":
    f = f[f["city"].astype(str) == city]

if hour != "All":
    f = f[f["hour_band"].astype(str) == hour]

if week != "All":
    f = f[f["week"].astype(str) == week]

if experiment_group != "All":
    f = f[
        f["experiment_group"].astype(str) == experiment_group
    ]

if status == "Delivered + refunds":
    f = f[
        f["status"].isin(["DELIVERED", "REFUNDED"])
    ]

elif status == "Delivered only":
    f = f[f["status"] == "DELIVERED"]


# Contribution analysis excludes cancelled and other non-economic statuses
delivered = f[f["status"] == "DELIVERED"].copy()

econ = f[
    f["status"].isin(["DELIVERED", "REFUNDED"])
].copy()


# --------------------------------------------------
# 6. KEY PERFORMANCE INDICATORS
# --------------------------------------------------

gmv = delivered["gmv"].sum()

aov = delivered["gmv"].mean()

cm = econ["contribution_margin"].sum()

cm_order = cm / max(1, len(delivered))

repeat = (
    delivered.groupby("customer_id").size().gt(1).mean()
    if len(delivered) else 0
)

if (
    "delivered_minutes" in delivered.columns
    and "promised_minutes" in delivered.columns
):
    valid_delivery = delivered[
        ["delivered_minutes", "promised_minutes"]
    ].dropna()

    ontime = (
        (
            valid_delivery["delivered_minutes"]
            <= valid_delivery["promised_minutes"]
        ).mean()
        if len(valid_delivery) else 0
    )
else:
    ontime = 0


st.subheader("Business Performance")

k = st.columns(6)

k[0].metric(
    "Delivered Orders",
    f"{len(delivered):,}"
)

k[1].metric(
    "GMV",
    f"₹{gmv:,.0f}"
)

k[2].metric(
    "Average Order Value",
    f"₹{aov:,.0f}" if pd.notna(aov) else "—"
)

k[3].metric(
    "Contribution Margin",
    f"₹{cm:,.0f}"
)

k[4].metric(
    "CM / Delivered Order",
    f"₹{cm_order:,.0f}"
)

k[5].metric(
    "On-time Delivery",
    f"{ontime:.1%}"
)

st.caption(
    f"Repeat rate (customers with 2+ delivered orders): {repeat:.1%}. "
    "Contribution analysis includes delivered and refunded orders; "
    "cancelled orders are excluded."
)


# --------------------------------------------------
# 7. CONTRIBUTION MARGIN ANALYSIS
# --------------------------------------------------

st.subheader("Contribution Margin Analysis")

left, right = st.columns(2)

# Hourly analysis
hourly = (
    econ.dropna(subset=["hour"])
    .groupby("hour", as_index=False)
    .agg(
        orders=("order_id", "count"),
        cm=("contribution_margin", "sum")
    )
)

if not hourly.empty:
    left.plotly_chart(
        px.bar(
            hourly,
            x="hour",
            y="cm",
            title="Contribution Margin by Hour (₹)",
            labels={
                "hour": "Hour of Day",
                "cm": "Contribution Margin (₹)"
            }
        ),
        use_container_width=True
    )
else:
    left.info("No hourly data available for these filters.")


# City analysis
citym = (
    econ.groupby("city", as_index=False)
    .agg(
        cm=("contribution_margin", "sum"),
        orders=("order_id", "count")
    )
)

if not citym.empty:
    right.plotly_chart(
        px.bar(
            citym,
            x="city",
            y="cm",
            title="Contribution Margin by City (₹)",
            labels={
                "city": "City",
                "cm": "Contribution Margin (₹)"
            }
        ),
        use_container_width=True
    )
else:
    right.info("No city data available for these filters.")


# --------------------------------------------------
# 8. EXPERIMENT ANALYSIS
# --------------------------------------------------

st.subheader("Randomized Experiment Readout")

if EXPERIMENT_METRICS_FILE.exists():

    try:
        ex = pd.read_csv(EXPERIMENT_METRICS_FILE)

        required_metrics = [
            "customer_id",
            "experiment_group",
            "orders",
            "converted",
            "contribution_margin"
        ]

        missing = [
            col for col in required_metrics
            if col not in ex.columns
        ]

        if missing:
            st.warning(
                f"Experiment metrics missing columns: {missing}"
            )
        else:
            exp_summary = (
                ex.groupby("experiment_group")
                .agg(
                    assigned_customers=("customer_id", "nunique"),
                    order_frequency=("orders", "mean"),
                    conversion_proxy=("converted", "mean"),
                    contribution_per_customer=(
                        "contribution_margin", "mean"
                    )
                )
                .reset_index()
            )

            st.dataframe(
                exp_summary,
                use_container_width=True
            )

            st.caption(
                "Conversion is a proxy based on the available customer "
                "metrics, not a true session-to-order conversion rate."
            )

    except Exception as error:
        st.warning(
            f"Could not display experiment analysis: {error}"
        )

else:
    st.info(
        "Experiment customer metrics file not found. "
        "Generate experiment_customer_metrics.csv to display results."
    )


# --------------------------------------------------
# 9. ORDER-LEVEL DRILL-DOWN
# --------------------------------------------------

st.subheader("Order-Level Drill-down")

drill_columns = [
    "order_id",
    "customer_id",
    "city",
    "created_at_ist",
    "hour_band",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "net_revenue",
    "rider_cost",
    "packaging_cost",
    "store_cost",
    "contribution_margin"
]

available_columns = [
    col for col in drill_columns
    if col in econ.columns
]

st.dataframe(
    econ[available_columns].head(500),
    use_container_width=True,
    hide_index=True
)

st.caption(
    f"Showing up to 500 orders from {len(econ):,} filtered "
    "delivered/refunded records."
)


# --------------------------------------------------
# 10. DATA SUMMARY
# --------------------------------------------------

with st.expander("View filtered data summary"):

    st.write("Filtered records:", len(f))

    st.write("Delivered records:", len(delivered))

    st.write("Delivered + refunded records:", len(econ))

    st.write("Cities:", f["city"].nunique())

    st.write("Date range:")

    if f["created_at_ist"].notna().any():
        st.write(
            f"{f['created_at_ist'].min()} to "
            f"{f['created_at_ist'].max()}"
        )
    else:
        st.write("No valid timestamps available.")
