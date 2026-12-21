
"""Zippto Night Owl reproducible cleaning + unit economics pipeline.
Run: python src/run_pipeline.py --input data/raw --output data/processed
"""
import argparse, json
from pathlib import Path
import numpy as np, pandas as pd

ALIASES={"blr":"Bengaluru","bangalore":"Bengaluru","bengaluru":"Bengaluru",
         "bombay":"Mumbai","mumbai":"Mumbai","gurgaon":"Gurugram",
         "gurugram":"Gurugram","hyd":"Hyderabad","hyderabad":"Hyderabad"}
def norm_city(v):
    s=str(v).strip().lower()
    return ALIASES.get(s,str(v).strip().title())
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--input",default="data/raw"); ap.add_argument("--output",default="data/processed")
    a=ap.parse_args(); inp=Path(a.input); out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
    orders=pd.read_csv(inp/"orders.csv")
    stores=pd.read_csv(inp/"stores.csv")
    costs=pd.read_csv(inp/"cost_rider_by_hour.csv")
    cfg=json.loads((inp/"cost_sheet.json").read_text())
    raw_n=len(orders)
    orders["city"]=orders.city.map(norm_city)
    has_z=orders.created_at.astype(str).str.endswith("Z")
    parsed=pd.to_datetime(orders.created_at.astype(str).str.replace("Z","",regex=False),errors="coerce")
    orders["created_at_ist"]=parsed+pd.to_timedelta(np.where(has_z,330,0),unit="m")
    orders=orders.sort_values(["order_id","source_system"]).drop_duplicates("order_id",keep="first")
    orders=orders.loc[~orders.is_test].copy()
    orders["hour"]=orders.created_at_ist.dt.hour
    orders["date_ist"]=orders.created_at_ist.dt.date
    orders["is_night"]=orders.hour.between(0,3)
    orders=orders.merge(stores[["store_id","night_enabled"]],on="store_id",how="left").merge(costs,on="hour",how="left")
    orders["net_revenue"]=cfg["gross_margin_on_goods"]*(orders.gmv-orders.discount)+orders.delivery_fee
    orders["is_delivered"]=orders.status.eq("DELIVERED")
    orders["is_refund"]=orders.status.eq("REFUNDED")
    orders["rider_cost"]=np.where(orders.is_delivered,orders.rider_cost_per_order,0)
    orders["packaging_cost"]=np.where(orders.is_delivered,cfg["packaging_cost_per_order"],0)
    nd=orders[orders.is_delivered & orders.is_night & orders.night_enabled]
    n=nd.groupby(["store_id","date_ist"]).size()
    alloc=(cfg["night_store_cost_per_store_per_night_inr"]/n).rename("store_cost_alloc")
    orders=orders.join(alloc,on=["store_id","date_ist"])
    orders["store_cost"]=np.where(orders.is_delivered & orders.is_night & orders.night_enabled,orders.store_cost_alloc.fillna(0),0)
    orders["contribution_margin"]=np.where(orders.is_delivered|orders.is_refund,
        orders.net_revenue-orders.rider_cost-orders.packaging_cost-orders.store_cost,np.nan)
    orders.to_csv(out/"orders_cleaned.csv",index=False)
    print(f"Input rows={raw_n:,}; output rows={len(orders):,}; duplicate IDs removed={raw_n-len(orders):,}")
if __name__=="__main__": main()
