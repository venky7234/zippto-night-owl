
import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path
st.set_page_config(page_title="Zippto Night Owl",layout="wide")
st.title("Zippto Night Owl | Night delivery economics")
p=Path(__file__).resolve().parents[1]/"data"/"processed"
df=pd.read_csv(p/"orders_cleaned.csv",parse_dates=["created_at_ist"])
df["week"]=df.created_at_ist.dt.to_period("W").astype(str)
exp_path=Path(__file__).resolve().parents[1]/"data"/"processed"/"experiment_assignment.csv"
exp=pd.read_csv(exp_path)
df=df.merge(exp[["customer_id","experiment_group"]],on="customer_id",how="left")
groups=st.columns(5)
cities=["All"]+sorted(df.city.dropna().unique())
city=groups[0].selectbox("City",cities)
hours=["All"]+sorted(df.hour_band.dropna().astype(str).unique())
hour=groups[1].selectbox("Hour band",hours)
weeks=["All"]+sorted(df.week.dropna().unique())
week=groups[2].selectbox("Week",weeks)
statuses=["Delivered + refunds","Delivered only","All statuses"]
status=groups[3].selectbox("Order status",statuses)
experiment_groups=["All"]+sorted(df.experiment_group.dropna().unique())
experiment_group=groups[4].selectbox("Experiment group",experiment_groups)
f=df.copy()
if city!="All": f=f[f.city==city]
if hour!="All": f=f[f.hour_band.astype(str)==hour]
if week!="All": f=f[f.week==week]
if experiment_group!="All": f=f[f.experiment_group==experiment_group]
if status=="Delivered + refunds": f=f[f.status.isin(["DELIVERED","REFUNDED"])]
elif status=="Delivered only": f=f[f.status=="DELIVERED"]
delivered=f[f.status=="DELIVERED"]
econ=f[f.status.isin(["DELIVERED","REFUNDED"])]
gmv=delivered.gmv.sum()
aov=delivered.gmv.mean()
cm=econ.contribution_margin.sum()
cm_order=cm/max(1,len(delivered))
repeat=(delivered.groupby("customer_id").size()>1).mean() if len(delivered) else 0
ontime=(delivered.delivered_minutes<=delivered.promised_minutes).mean() if len(delivered) else 0
k=st.columns(6)
k[0].metric("Delivered orders",f"{len(delivered):,}")
k[1].metric("GMV",f"₹{gmv:,.0f}")
k[2].metric("AOV",f"₹{aov:,.0f}" if pd.notna(aov) else "—")
k[3].metric("Contribution margin",f"₹{cm:,.0f}")
k[4].metric("CM / delivered order",f"₹{cm_order:,.0f}")
k[5].metric("On-time %",f"{ontime:.1%}")
st.caption(f"Repeat rate (2+ delivered orders among customers in filtered data): {repeat:.1%}. Contribution excludes cancelled orders and treats refunds as negative revenue adjustments.")
left,right=st.columns(2)
hourly=econ.groupby("hour",as_index=False).agg(orders=("order_id","count"),cm=("contribution_margin","sum"))
left.plotly_chart(px.bar(hourly,x="hour",y="cm",title="Contribution margin by hour (₹)"),use_container_width=True)
citym=econ.groupby("city",as_index=False).agg(cm=("contribution_margin","sum"),orders=("order_id","count"))
right.plotly_chart(px.bar(citym,x="city",y="cm",title="Contribution margin by city (₹)"),use_container_width=True)
st.subheader("Experiment readout")
try:
    ex=pd.read_csv(p/"experiment_customer_metrics.csv")
    exp_summary=ex.groupby("experiment_group").agg(assigned_customers=("customer_id","count"),
        order_frequency=("orders","mean"),conversion_proxy=("converted","mean"),
        contribution_per_customer=("contribution_margin","mean")).reset_index()
    st.dataframe(exp_summary,use_container_width=True)
except FileNotFoundError: st.info("Run the full notebook/report build to generate experiment metrics.")
st.subheader("Drill-down")
st.dataframe(econ[["order_id","customer_id","city","created_at_ist","hour_band","status","gmv","discount","delivery_fee","net_revenue","rider_cost","packaging_cost","store_cost","contribution_margin"]].head(500),use_container_width=True)
