import numpy as np
import pandas as pd
import streamlit as st
import plotly.express as px
from config.settings import PALETTE
from services.data_loader import preload_gold_tables
from services.analytics import prepare_fact_orders
from components.ui import (
    render_page_header,
    render_story_callout,
    render_metric_strip,
    render_chart_header,
    apply_olist_plotly_theme,
)


def render() -> None:
    render_page_header(
        kicker="CHAPTER 04 • LOGISTICS SLA & FINTECH",
        title="Delivery Delay Penalty & Installment Behavior",
        subtitle="Proving how missed delivery SLAs polarize 1-star reviews and how credit installments drive ticket size",
        badge_text="Gold: fact_orders + fact_payments",
    )

    with st.spinner("Loading Delivery SLA & Payment tables..."):
        try:
            tables = preload_gold_tables(["fact_orders", "fact_payments"])
            df_orders = prepare_fact_orders(tables["fact_orders"])
            raw_payments = tables["fact_payments"]
        except Exception as exc:
            st.error(f"Failed to load Gold tables: {exc}")
            return

    delivered = df_orders.dropna(subset=["delivery_duration_days", "is_late_delivery"]).copy()
    delivered["is_late_delivery"] = delivered["is_late_delivery"].astype(bool)

    avg_delivery_days = float(delivered["delivery_duration_days"].mean()) if not delivered.empty else 0.0
    late_rate = float(delivered["is_late_delivery"].mean() * 100.0) if not delivered.empty else 0.0

    on_time_score = float(delivered.loc[~delivered["is_late_delivery"], "avg_review_score"].mean())
    late_score = float(delivered.loc[delivered["is_late_delivery"], "avg_review_score"].mean())
    score_drop = on_time_score - late_score

    df_pay = raw_payments.copy()
    df_pay["payment_value"] = pd.to_numeric(df_pay["payment_value"], errors="coerce").fillna(0.0)
    df_pay["payment_installments"] = pd.to_numeric(df_pay["payment_installments"], errors="coerce").fillna(1)
    avg_installments = float(df_pay["payment_installments"].mean())

    render_story_callout(
        f"<strong>The Delay Penalty Proof:</strong> On-time orders earn <strong>{on_time_score:.2f} ★</strong>, whereas orders delivered "
        f"after the estimated SLA collapse by <strong>-{score_drop:.2f} stars</strong> to <strong>{late_score:.2f} ★</strong>—with 1-star reviews "
        f"spiking dramatically once delays exceed 3 days."
    )

    render_metric_strip([
        ("Avg Delivery Lead Time", f"{avg_delivery_days:.1f} Days", "Order purchase to customer doorstep"),
        ("Late Delivery Rate", f"{late_rate:.1f}%", "Delivered past estimated delivery date"),
        ("SLA Review Score Gap", f"{on_time_score:.2f} vs {late_score:.2f} ★", f"-{score_drop:.2f} ★ penalty when late"),
        ("Avg Credit Installments", f"{avg_installments:.1f}x", f"Across {len(df_pay):,} payment transactions"),
    ])

    delivered["delay_days"] = (
        (delivered["order_delivered_customer_date"] - delivered["order_estimated_delivery_date"])
        .dt.total_seconds()
        / 86400.0
    )
    bins = [-np.inf, -3, 0, 3, 7, np.inf]
    labels = ["Early (>3d)", "On-Time (0–3d)", "Late (1–3d)", "Late (4–7d)", "Late (>7d)"]
    delivered["sla_bucket"] = pd.cut(delivered["delay_days"], bins=bins, labels=labels)

    # Row 1: 6:6 Split — Delay Penalty Cliff + 100% Stacked Star Polarity
    c1, c2 = st.columns([6, 6])
    with c1:
        with st.container(border=True):
            render_chart_header(
                "The Delay Penalty Cliff (Avg Review Score by SLA Bucket)",
                "Average star rating drops immediately once an order crosses the estimated date",
            )
            sla_agg = (
                delivered.groupby("sla_bucket", observed=False, as_index=False)
                .agg(avg_score=("avg_review_score", "mean"), order_count=("order_id", "nunique"))
            )
            fig_sla = px.bar(
                sla_agg,
                x="sla_bucket",
                y="avg_score",
                text="avg_score",
                color="sla_bucket",
                color_discrete_sequence=[
                    PALETTE["primary_blue"],
                    PALETTE["secondary_blue"],
                    PALETTE["soft_blue"],
                    PALETTE["body_text"],
                    PALETTE["deep_navy"],
                ],
            )
            fig_sla.update_traces(texttemplate="%{text:.2f} ★", textposition="outside", cliponaxis=False)
            fig_sla.update_layout(xaxis_title="Delivery Timing vs. Estimated Date", yaxis_title="Avg Rating (1–5)", yaxis_range=[0, 5.4])
            st.plotly_chart(apply_olist_plotly_theme(fig_sla, height=340), use_container_width=True)

    with c2:
        with st.container(border=True):
            render_chart_header(
                "Star Rating Polarity Across SLA Buckets (100% Share)",
                "Shows how 5-star dominance flips into 1-star complaints as delays worsen",
            )
            star_df = delivered.dropna(subset=["sla_bucket", "avg_review_score"]).copy()
            star_df["star_label"] = star_df["avg_review_score"].round().clip(1, 5).astype(int).astype(str) + " ★"
            star_mix = (
                star_df.groupby(["sla_bucket", "star_label"], observed=False, as_index=False)
                .size()
                .rename(columns={"size": "cnt"})
            )
            star_mix["pct"] = star_mix.groupby("sla_bucket", observed=False)["cnt"].transform(lambda s: s / s.sum() * 100.0)
            fig_pol = px.bar(
                star_mix,
                x="sla_bucket",
                y="pct",
                color="star_label",
                barmode="stack",
                color_discrete_map={
                    "5 ★": PALETTE["primary_blue"],
                    "4 ★": PALETTE["secondary_blue"],
                    "3 ★": PALETTE["soft_blue"],
                    "2 ★": PALETTE["muted_text"],
                    "1 ★": PALETTE["deep_navy"],
                },
                labels={"sla_bucket": "Delivery Bucket", "pct": "Share of Reviews (%)", "star_label": "Rating"},
            )
            st.plotly_chart(apply_olist_plotly_theme(fig_pol, height=340, show_legend=True), use_container_width=True)

    # Row 2: 5:7 Split — Payment Mix + Installment Ticket Curve
    c3, c4 = st.columns([5, 7])
    with c3:
        with st.container(border=True):
            render_chart_header(
                "Payment Method Share (Total Paid R$)",
                "Credit card financing dominates Brazilian e-commerce",
            )
            pay_mix = (
                df_pay.groupby("payment_type", as_index=False)
                .agg(total_paid=("payment_value", "sum"), tx_count=("order_id", "count"))
                .sort_values("total_paid", ascending=True)
            )
            pay_mix["payment_label"] = pay_mix["payment_type"].str.replace("_", " ").str.title()
            fig_pay = px.bar(pay_mix, x="total_paid", y="payment_label", orientation="h", text="tx_count", color_discrete_sequence=[PALETTE["primary_blue"]])
            fig_pay.update_traces(texttemplate="%{text:,} tx", textposition="outside", cliponaxis=False)
            fig_pay.update_layout(xaxis_title="Total Paid (R$)", yaxis_title="")
            st.plotly_chart(apply_olist_plotly_theme(fig_pay, height=300), use_container_width=True)

    with c4:
        with st.container(border=True):
            render_chart_header(
                "Installment Tiers vs. Average Ticket Size",
                "Multi-month credit plans unlock 3x higher average order tickets",
            )
            inst_df = df_pay[df_pay["payment_installments"].between(1, 12)].copy()
            inst_agg = (
                inst_df.groupby("payment_installments", as_index=False)
                .agg(avg_ticket=("payment_value", "mean"), tx_count=("order_id", "count"))
                .sort_values("payment_installments")
            )
            fig_inst = px.bar(inst_agg, x="payment_installments", y="avg_ticket", color_discrete_sequence=[PALETTE["secondary_blue"]])
            fig_inst.update_layout(xaxis=dict(title="Installments (Months)", dtick=1), yaxis=dict(title="Avg Payment (R$)"))
            st.plotly_chart(apply_olist_plotly_theme(fig_inst, height=300), use_container_width=True)