import json
from typing import Dict, Any
import pandas as pd
import numpy as np


def parse_bronze_orders_stream(df_bronze: pd.DataFrame) -> Dict[str, Any]:
    """
    Parse the exact Bronze Delta schema:
      - raw_json (string matching producer.py payload)
      - event_hub_time (timestamp)
      - bronze_ingested_at (timestamp)
    """
    if df_bronze is None or df_bronze.empty:
        return {
            "total_events": 0,
            "unique_orders": 0,
            "unique_customers": 0,
            "last_ingested_at": None,
            "last_event_hub_time": None,
            "events_df": pd.DataFrame(),
            "event_type_counts": pd.DataFrame(),
        }

    df = df_bronze.copy()
    for ts_col in ["event_hub_time", "bronze_ingested_at"]:
        if ts_col in df.columns:
            df[ts_col] = pd.to_datetime(df[ts_col], errors="coerce")

    def _safe_parse(raw_val: Any) -> Dict[str, Any]:
        if isinstance(raw_val, dict):
            return raw_val
        if not isinstance(raw_val, str) or not raw_val.strip():
            return {}
        try:
            return json.loads(raw_val)
        except json.JSONDecodeError:
            return {}

    parsed_records = df["raw_json"].apply(_safe_parse) if "raw_json" in df.columns else pd.Series([{}] * len(df))

    df["event_id"] = parsed_records.apply(lambda x: x.get("event_id"))
    df["order_id"] = parsed_records.apply(lambda x: x.get("order_id"))
    df["customer_id"] = parsed_records.apply(lambda x: x.get("customer_id"))
    df["event_type"] = parsed_records.apply(lambda x: x.get("event_type", "UNKNOWN")).fillna("UNKNOWN")
    df["original_event_time"] = pd.to_datetime(
        parsed_records.apply(lambda x: x.get("original_event_time")), errors="coerce"
    )
    df["replay_time"] = pd.to_datetime(
        parsed_records.apply(lambda x: x.get("replay_time")), errors="coerce"
    )
    df["schema_version"] = parsed_records.apply(lambda x: x.get("schema_version"))
    df["estimated_delivery_date"] = parsed_records.apply(lambda x: x.get("estimated_delivery_date"))

    def _extract_item_summary(payload: Dict[str, Any]):
        items = payload.get("items")
        if not isinstance(items, list) or len(items) == 0:
            return 0, np.nan
        total_val = sum(
            float(it.get("price", 0) or 0) + float(it.get("freight_value", 0) or 0)
            for it in items
            if isinstance(it, dict)
        )
        return len(items), round(total_val, 2)

    item_stats = parsed_records.apply(_extract_item_summary)
    df["items_in_event"] = item_stats.apply(lambda t: t[0])
    df["purchase_gross_brl"] = item_stats.apply(lambda t: t[1])

    last_ingested = df["bronze_ingested_at"].max() if "bronze_ingested_at" in df.columns else None
    last_eh_time = df["event_hub_time"].max() if "event_hub_time" in df.columns else None

    event_type_counts = (
        df.groupby("event_type", as_index=False)
        .size()
        .rename(columns={"size": "event_count"})
        .sort_values("event_count", ascending=False)
    )

    sort_col = "bronze_ingested_at" if "bronze_ingested_at" in df.columns else "replay_time"
    df_sorted = df.sort_values(sort_col, ascending=False, na_position="last")

    return {
        "total_events": int(len(df)),
        "unique_orders": int(df["order_id"].dropna().nunique()),
        "unique_customers": int(df["customer_id"].dropna().nunique()),
        "last_ingested_at": last_ingested,
        "last_event_hub_time": last_eh_time,
        "events_df": df_sorted,
        "event_type_counts": event_type_counts,
    }


def prepare_fact_orders(df_orders: pd.DataFrame) -> pd.DataFrame:
    """Normalize numeric and timestamp columns from Gold fact_orders."""
    df = df_orders.copy()
    numeric_cols = [
        "item_count",
        "distinct_product_count",
        "distinct_seller_count",
        "merchandise_value",
        "freight_value",
        "gross_order_value",
        "total_paid_value",
        "payment_count",
        "max_installments",
        "avg_review_score",
        "delivery_duration_days",
    ]
    for col in numeric_cols:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors="coerce")

    for ts_col in [
        "order_purchase_timestamp",
        "order_approved_at",
        "order_delivered_carrier_date",
        "order_delivered_customer_date",
        "order_estimated_delivery_date",
    ]:
        if ts_col in df.columns:
            df[ts_col] = pd.to_datetime(df[ts_col], errors="coerce")

    df["purchase_month"] = df["order_purchase_timestamp"].dt.to_period("M").dt.to_timestamp()
    return df


def compute_pareto_categories(df_items: pd.DataFrame, df_products: pd.DataFrame) -> pd.DataFrame:
    """
    Join fact_order_items with dim_product on product_sk to compute
    category GMV and cumulative Pareto share without double-counting.
    """
    items = df_items.copy()
    items["item_price"] = pd.to_numeric(items["item_price"], errors="coerce").fillna(0.0)
    items["freight_value"] = pd.to_numeric(items["freight_value"], errors="coerce").fillna(0.0)
    items["total_item_value"] = pd.to_numeric(items["total_item_value"], errors="coerce").fillna(0.0)

    prods = df_products[["product_sk", "category_name_en"]].drop_duplicates("product_sk")
    merged = items.merge(prods, on="product_sk", how="left")
    merged["category_name_en"] = merged["category_name_en"].fillna("uncategorized")

    cat_agg = (
        merged.groupby("category_name_en", as_index=False)
        .agg(
            total_gmv=("total_item_value", "sum"),
            merchandise_rev=("item_price", "sum"),
            freight_rev=("freight_value", "sum"),
            items_sold=("order_item_id", "count"),
            unique_orders=("order_id", "nunique"),
        )
        .sort_values("total_gmv", ascending=False)
        .reset_index(drop=True)
    )
    grand_total = cat_agg["total_gmv"].sum()
    cat_agg["gmv_share_pct"] = np.where(grand_total > 0, (cat_agg["total_gmv"] / grand_total) * 100.0, 0.0)
    cat_agg["cumulative_pct"] = cat_agg["gmv_share_pct"].cumsum()
    cat_agg["category_label"] = cat_agg["category_name_en"].str.replace("_", " ").str.title()
    return cat_agg