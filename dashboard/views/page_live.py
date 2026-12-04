import pandas as pd
import streamlit as st
import plotly.express as px
from config.settings import PALETTE
from services.data_loader import load_bronze_orders_stream
from services.analytics import parse_bronze_orders_stream
from components.ui import (
    render_page_header,
    render_story_callout,
    render_metric_strip,
    render_chart_header,
    apply_olist_plotly_theme,
)


def render() -> None:
    render_page_header(
        kicker="CHAPTER 01 • STREAMING PIPELINE TELEMETRY",
        title="Live Operations — Event Hubs & Bronze Stream Monitor",
        subtitle="Real-time ingestion health, end-to-end latency, and order state progression in bronze/orders_stream",
        badge_text="Bronze Delta Sink (trigger: availableNow)",
    )

    c_info, c_btn = st.columns([4, 1])
    with c_info:
        st.caption(
            "Pipeline Path: `producer.py` → Azure Event Hubs (`olist-orders-stream`) → Databricks Structured Streaming → ADLS Gen2 Delta."
        )
    with c_btn:
        if st.button("Refresh Batch", use_container_width=True):
            st.toast("Reloaded latest micro-batch from ADLS Gen2.")

    with st.spinner("Reading Bronze Delta sink..."):
        try:
            df_bronze, source_label = load_bronze_orders_stream()
            metrics = parse_bronze_orders_stream(df_bronze)
        except Exception as exc:
            st.error(f"Could not load Bronze streaming table: {exc}")
            return

    if metrics["total_events"] == 0:
        st.info("No events ingested yet in `bronze/orders_stream`.")
        return

    df_ev = metrics["events_df"].copy()

    # Calculate true Streaming Ingestion Latency (replay_time -> event_hub_time)
    if "replay_time" in df_ev.columns and "event_hub_time" in df_ev.columns:
        df_ev["replay_utc"] = pd.to_datetime(df_ev["replay_time"], utc=True, errors="coerce")
        df_ev["eh_utc"] = pd.to_datetime(df_ev["event_hub_time"], utc=True, errors="coerce")
        df_ev["eh_latency_sec"] = (df_ev["eh_utc"] - df_ev["replay_utc"]).dt.total_seconds().clip(lower=0)
        median_latency = float(df_ev["eh_latency_sec"].median()) if df_ev["eh_latency_sec"].notna().any() else 0.0
    else:
        median_latency = 0.0

    # Aggregate at order_id grain so every row shows complete order context (no None values)
    stage_rank = {"ORDER_PURCHASED": 1, "ORDER_APPROVED": 2, "ORDER_SHIPPED": 3, "ORDER_DELIVERED": 4}
    df_ev["stage_rank"] = df_ev["event_type"].map(stage_rank).fillna(0)

    order_live = (
        df_ev.dropna(subset=["order_id"])
        .sort_values(["order_id", "stage_rank", "bronze_ingested_at"])
        .groupby("order_id", as_index=False)
        .agg(
            current_stage=("event_type", "last"),
            events_received=("event_id", "count"),
            customer_id=("customer_id", "first"),
            items_count=("items_in_event", "max"),
            order_value_brl=("purchase_gross_brl", "max"),
            last_updated_utc=("bronze_ingested_at", "max"),
        )
        .sort_values("last_updated_utc", ascending=False)
    )

    total_streamed_gmv = float(order_live["order_value_brl"].dropna().sum())
    delivered_live = int((order_live["current_stage"] == "ORDER_DELIVERED").sum())
    last_ingested_str = (
        metrics["last_ingested_at"].strftime("%H:%M:%S UTC")
        if metrics["last_ingested_at"] is not None
        else "N/A"
    )

    render_story_callout(
        f"<strong>Data Engineering Health:</strong> Ingested <strong>{metrics['total_events']:,} raw JSON events</strong> "
        f"representing <strong>{len(order_live):,} live orders</strong> (totaling <strong>R$ {total_streamed_gmv:,.2f}</strong>) "
        f"with a median Producer-to-EventHub transit latency of <strong>{median_latency:.2f} seconds</strong>."
    )

    render_metric_strip([
        ("Bronze Events Ingested", f"{metrics['total_events']:,}", f"Storage: {source_label}"),
        ("Live Tracked Orders", f"{len(order_live):,}", f"{delivered_live:,} reached ORDER_DELIVERED"),
        ("Streamed Batch GMV", f"R$ {total_streamed_gmv:,.2f}", "Reconstructed from purchase payloads"),
        ("Median Transit Latency", f"{median_latency:.2f} sec", f"Last batch landed at {last_ingested_str}"),
    ])

    c_left, c_right = st.columns([6, 6])
    with c_left:
        with st.container(border=True):
            render_chart_header(
                "Current Order State Progression (Live Batch)",
                "Where each streamed order currently sits in the fulfillment lifecycle",
            )
            state_counts = (
                order_live.groupby("current_stage", as_index=False)
                .size()
                .rename(columns={"size": "orders"})
            )
            state_counts["rank"] = state_counts["current_stage"].map(stage_rank).fillna(9)
            state_counts = state_counts.sort_values("rank")
            fig_st = px.bar(
                state_counts,
                x="current_stage",
                y="orders",
                text="orders",
                color="current_stage",
                color_discrete_sequence=[
                    PALETTE["soft_blue"],
                    PALETTE["secondary_blue"],
                    PALETTE["primary_blue"],
                    PALETTE["deep_navy"],
                ],
            )
            fig_st.update_traces(textposition="outside", cliponaxis=False)
            fig_st.update_layout(xaxis_title="Latest Order Milestone", yaxis_title="Unique Orders")
            st.plotly_chart(apply_olist_plotly_theme(fig_st, height=300), use_container_width=True)

    with c_right:
        with st.container(border=True):
            render_chart_header(
                "Event Volume by Lifecycle Milestone",
                "Total streaming events processed per milestone type",
            )
            ev_counts = metrics["event_type_counts"]
            fig_ev = px.bar(
                ev_counts,
                x="event_count",
                y="event_type",
                orientation="h",
                text="event_count",
                color_discrete_sequence=[PALETTE["primary_blue"]],
            )
            fig_ev.update_traces(textposition="outside", cliponaxis=False)
            fig_ev.update_layout(xaxis_title="Total Events", yaxis_title="")
            fig_ev.update_yaxes(categoryorder="total ascending")
            st.plotly_chart(apply_olist_plotly_theme(fig_ev, height=300), use_container_width=True)

    with st.container(border=True):
        render_chart_header(
            "Live Order State Table (Reconstructed from Streamed Events)",
            "Deduplicated by order_id — showing current milestone, item count, and order value without raw JSON",
        )
        clean_table = order_live.head(25).copy()
        clean_table["order_value_brl"] = clean_table["order_value_brl"].fillna(0.0).map(lambda v: f"R$ {v:,.2f}" if v > 0 else "In-Flight Update")
        clean_table["items_count"] = clean_table["items_count"].fillna(0).astype(int)
        clean_table = clean_table.rename(columns={
            "order_id": "Order ID",
            "current_stage": "Latest Milestone",
            "events_received": "Events Seen",
            "items_count": "Items",
            "order_value_brl": "Order Value",
            "last_updated_utc": "Last Ingested (UTC)",
        })
        st.dataframe(
            clean_table[["Order ID", "Latest Milestone", "Events Seen", "Items", "Order Value", "Last Ingested (UTC)"]],
            use_container_width=True,
            hide_index=True,
        )