import json
import urllib.request
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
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


@st.cache_data(ttl=86400, persist="disk", show_spinner=False)
def get_brazil_states_geojson() -> dict:
    url = "https://raw.githubusercontent.com/codeforamerica/click_that_hood/master/public/data/brazil-states.geojson"
    with urllib.request.urlopen(url, timeout=10) as resp:
        return json.loads(resp.read().decode("utf-8"))


def render() -> None:
    render_page_header(
        kicker="CHAPTER 02 • COMMERCIAL & GEOGRAPHIC INTELLIGENCE",
        title="Executive Sales & Brazilian Market Footprint",
        subtitle="Order-grain reconciled GMV, Black Friday surge dynamics, and interactive state-level demand map",
        badge_text="Gold: fact_orders + dim_customer",
    )

    with st.spinner("Loading Gold commercial & geo tables..."):
        try:
            tables = preload_gold_tables(["fact_orders", "dim_customer"])
            df = prepare_fact_orders(tables["fact_orders"])
            df_cust = tables["dim_customer"].copy()
        except Exception as exc:
            st.error(f"Failed to load Gold tables: {exc}")
            return

    f1, f2 = st.columns([2, 3])
    min_date = df["order_purchase_timestamp"].min().date()
    max_date = df["order_purchase_timestamp"].max().date()
    with f1:
        date_range = st.date_input("Purchase Window", value=(min_date, max_date), min_value=min_date, max_value=max_date)
    with f2:
        all_statuses = sorted(df["order_status"].dropna().unique().tolist())
        selected_statuses = st.multiselect("Order Status", options=all_statuses, default=all_statuses)

    if isinstance(date_range, tuple) and len(date_range) == 2:
        start_d, end_d = date_range
        filtered = df[
            (df["order_purchase_timestamp"].dt.date >= start_d)
            & (df["order_purchase_timestamp"].dt.date <= end_d)
            & (df["order_status"].isin(selected_statuses))
        ].copy()
    else:
        filtered = df[df["order_status"].isin(selected_statuses)].copy()

    if filtered.empty:
        st.warning("No orders match the selected filters.")
        return

    cust_slim = df_cust[["customer_sk", "customer_unique_id", "state"]].drop_duplicates("customer_sk")
    filtered = filtered.merge(cust_slim, on="customer_sk", how="left")

    total_orders = int(filtered["order_id"].nunique())
    unique_buyers = int(filtered["customer_unique_id"].nunique())
    repeat_buyers = int((filtered.groupby("customer_unique_id")["order_id"].nunique() > 1).sum())
    repeat_rate = (repeat_buyers / unique_buyers * 100.0) if unique_buyers > 0 else 0.0

    gross_val = float(filtered["gross_order_value"].sum())
    merch_val = float(filtered["merchandise_value"].sum())
    freight_val = float(filtered["freight_value"].sum())
    aov = gross_val / total_orders if total_orders > 0 else 0.0
    freight_share = (freight_val / merch_val * 100.0) if merch_val > 0 else 0.0

    render_story_callout(
        f"<strong>Commercial Story:</strong> Olist captured <strong>R$ {gross_val / 1e6:.2f}M</strong> across <strong>{total_orders:,} orders</strong>, "
        f"peaking sharply during <strong>November 2017 (Black Friday)</strong>. However, <strong>{100 - repeat_rate:.1f}% of buyers</strong> are single-purchase customers, "
        f"and Southeast Brazil (SP, RJ, MG) concentrates the majority of platform GMV."
    )

    render_metric_strip([
        ("Gross Order Value (GMV)", f"R$ {gross_val / 1e6:.2f}M", f"Merch R$ {merch_val / 1e6:.2f}M + Freight R$ {freight_val / 1e6:.2f}M"),
        ("Total Orders", f"{total_orders:,}", f"Average Order Value: R$ {aov:,.2f}"),
        ("One-Time vs. Repeat", f"{repeat_rate:.2f}% Repeat", f"{repeat_buyers:,} repeat of {unique_buyers:,} unique buyers"),
        ("Freight Cost Ratio", f"{freight_share:.1f}%", "Shipping cost relative to item value"),
    ])

    # Row 1: Asymmetric 7:5 Split — Interactive Brazil Choropleth Map + Buyer Retention Donut
    col_map, col_ret = st.columns([7, 5])
    with col_map:
        with st.container(border=True):
            render_chart_header(
                "Brazil Marketplace Footprint (Interactive State Choropleth)",
                "Hover over any Brazilian state to inspect GMV, order volume, AOV, and average delivery days",
            )
            geo_state = (
                filtered.dropna(subset=["state"])
                .groupby("state", as_index=False)
                .agg(
                    gmv=("gross_order_value", "sum"),
                    orders=("order_id", "nunique"),
                    avg_freight=("freight_value", "mean"),
                    avg_delivery=("delivery_duration_days", "mean"),
                )
            )
            geo_state["aov"] = (geo_state["gmv"] / geo_state["orders"]).round(2)
            geo_state["gmv_fmt"] = geo_state["gmv"].map(lambda x: f"R$ {x:,.0f}")
            geo_state["avg_delivery"] = geo_state["avg_delivery"].round(1)

            try:
                brazil_geo = get_brazil_states_geojson()
                fig_map = px.choropleth(
                    geo_state,
                    geojson=brazil_geo,
                    locations="state",
                    featureidkey="properties.sigla",
                    color="gmv",
                    hover_name="state",
                    hover_data={
                        "state": False,
                        "gmv": False,
                        "gmv_fmt": True,
                        "orders": ":,",
                        "aov": ":,.2f",
                        "avg_delivery": ":.1f",
                    },
                    color_continuous_scale=[
                        PALETTE["light_blue"],
                        PALETTE["soft_blue"],
                        PALETTE["primary_blue"],
                        PALETTE["deep_navy"],
                    ],
                    labels={
                        "gmv": "GMV (R$)",
                        "gmv_fmt": "Total GMV",
                        "orders": "Total Orders",
                        "aov": "Avg Order Value (R$)",
                        "avg_delivery": "Avg Delivery (Days)",
                    },
                )
                fig_map.update_geos(fitbounds="locations", visible=False)
                fig_map.update_layout(
                    height=370,
                    margin=dict(l=0, r=0, t=0, b=0),
                    paper_bgcolor=PALETTE["white"],
                    coloraxis_colorbar=dict(title="GMV (R$)", thickness=12, len=0.75),
                )
                st.plotly_chart(fig_map, use_container_width=True)
            except Exception:
                top_st = geo_state.sort_values("gmv", ascending=True).tail(10)
                fig_fb = px.bar(top_st, x="gmv", y="state", orientation="h", color_discrete_sequence=[PALETTE["primary_blue"]])
                st.plotly_chart(apply_olist_plotly_theme(fig_fb, height=370), use_container_width=True)

    with col_ret:
        with st.container(border=True):
            render_chart_header(
                "Customer Retention Reality (Single vs. Repeat)",
                "Proves why Olist prioritizes continuous seller & buyer acquisition",
            )
            one_time = max(unique_buyers - repeat_buyers, 0)
            donut_df = pd.DataFrame({
                "Segment": ["One-Time Buyers", "Repeat Buyers (2+ Orders)"],
                "Buyers": [one_time, repeat_buyers],
            })
            fig_donut = px.pie(
                donut_df,
                names="Segment",
                values="Buyers",
                hole=0.64,
                color="Segment",
                color_discrete_map={
                    "One-Time Buyers": PALETTE["soft_blue"],
                    "Repeat Buyers (2+ Orders)": PALETTE["primary_blue"],
                },
            )
            fig_donut.update_traces(textinfo="percent+label", textposition="outside")
            fig_donut.add_annotation(
                text=f"<b>{unique_buyers:,}</b><br><span style='font-size:11px;color:#696D8C'>Unique Buyers</span>",
                x=0.5, y=0.5, showarrow=False, font=dict(size=16, color=PALETTE["deep_navy"]),
            )
            st.plotly_chart(apply_olist_plotly_theme(fig_donut, height=370, show_legend=False), use_container_width=True)

    # Row 2: Full-width Monthly Revenue & Black Friday Storyline
    with st.container(border=True):
        render_chart_header(
            "Monthly Gross Order Value & Order Expansion (2016–2018)",
            "Highlighted peak marks the Nov 2017 Black Friday inflection point",
        )
        monthly = (
            filtered.groupby("purchase_month", as_index=False)
            .agg(gmv=("gross_order_value", "sum"), orders=("order_id", "nunique"))
            .sort_values("purchase_month")
        )
        max_gmv = monthly["gmv"].max() if not monthly.empty else 0
        bar_colors = [
            PALETTE["primary_blue"] if v == max_gmv else PALETTE["soft_blue"]
            for v in monthly["gmv"]
        ]
        fig_trend = go.Figure()
        fig_trend.add_trace(go.Bar(x=monthly["purchase_month"], y=monthly["gmv"], name="Monthly GMV (R$)", marker_color=bar_colors))
        fig_trend.add_trace(
            go.Scatter(
                x=monthly["purchase_month"],
                y=monthly["orders"],
                name="Order Count",
                yaxis="y2",
                mode="lines+markers",
                line=dict(color=PALETTE["deep_navy"], width=2.5),
                marker=dict(size=6, color=PALETTE["deep_navy"]),
            )
        )
        fig_trend = apply_olist_plotly_theme(fig_trend, height=310, show_legend=True)
        fig_trend.update_layout(
            yaxis=dict(title="GMV (R$)"),
            yaxis2=dict(title="Orders", overlaying="y", side="right", showgrid=False, tickfont=dict(color=PALETTE["deep_navy"])),
        )
        st.plotly_chart(fig_trend, use_container_width=True)