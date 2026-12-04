import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from config.settings import PALETTE
from services.data_loader import preload_gold_tables
from services.analytics import compute_pareto_categories
from components.ui import (
    render_page_header,
    render_story_callout,
    render_metric_strip,
    render_chart_header,
    apply_olist_plotly_theme,
)


def render() -> None:
    render_page_header(
        kicker="CHAPTER 03 • ASSORTMENT ECONOMICS & SELLER FUNNEL",
        title="Category Pareto, Freight Weight Matrix & Seller Funnel",
        subtitle="80/20 category concentration, product weight vs. shipping burden, and B2B seller acquisition ROI",
        badge_text="Gold: Items + Products + Marketing Leads",
    )

    with st.spinner("Loading Gold assortment & seller funnel tables..."):
        try:
            tables = preload_gold_tables([
                "fact_order_items",
                "dim_customer",
                "dim_product",
                "fact_marketing_leads",
                "dim_acquisition_origin",
            ])
        except Exception as exc:
            st.error(f"Failed to load Gold tables: {exc}")
            return

    df_items = tables["fact_order_items"]
    df_customers = tables["dim_customer"]
    df_products = tables["dim_product"]
    df_leads = tables["fact_marketing_leads"].copy()
    df_origins = tables["dim_acquisition_origin"]

    states = ["All States"] + sorted(df_customers["state"].dropna().unique().tolist())
    selected_state = st.selectbox("Filter Assortment & Demand by Customer State", options=states, index=0)

    cust_sub = df_customers if selected_state == "All States" else df_customers[df_customers["state"] == selected_state]
    valid_cust_sks = set(cust_sub["customer_sk"].dropna())
    items_sub = df_items[df_items["customer_sk"].isin(valid_cust_sks)].copy()

    pareto_df = compute_pareto_categories(items_sub, df_products)
    top_80_count = int((pareto_df["cumulative_pct"] <= 80.0).sum()) + 1 if not pareto_df.empty else 0

    df_leads["is_closed_deal"] = df_leads["is_closed_deal"].astype(bool)
    df_leads["attributed_gmv_brl"] = pd.to_numeric(df_leads["attributed_gmv_brl"], errors="coerce").fillna(0.0)
    df_leads["days_to_close"] = pd.to_numeric(df_leads["days_to_close"], errors="coerce")

    total_mqls = int(df_leads["mql_id"].nunique())
    closed_deals = int(df_leads["is_closed_deal"].sum())
    conv_rate = (closed_deals / total_mqls * 100.0) if total_mqls > 0 else 0.0
    attributed_gmv = float(df_leads["attributed_gmv_brl"].sum())

    render_story_callout(
        f"<strong>Assortment & Growth Story:</strong> Just <strong>{top_80_count} core categories</strong> drive 80% of platform GMV, "
        f"while heavy categories suffer disproportionate freight ratios. On the supply side, Olist converted <strong>{closed_deals:,} of {total_mqls:,} MQLs ({conv_rate:.1f}%)</strong> "
        f"into active marketplace sellers generating <strong>R$ {attributed_gmv:,.2f}</strong> in attributed revenue."
    )

    render_metric_strip([
        ("80% Revenue Concentration", f"{top_80_count} Categories", f"Out of {len(pareto_df)} active English categories"),
        ("Active Sellers", f"{items_sub['seller_sk'].nunique():,}", f"Serving {cust_sub['customer_unique_id'].nunique():,} unique buyers"),
        ("MQL -> Seller Conversion", f"{conv_rate:.1f}%", f"{closed_deals:,} closed deals from {total_mqls:,} leads"),
        ("New Seller Attributed GMV", f"R$ {attributed_gmv / 1e3:,.1f}K", f"Median onboarding cycle: {df_leads['days_to_close'].median():.0f} days"),
    ])

    # Row 1: 7:5 Split — Category Pareto + Weight vs Freight Matrix
    c_left, c_right = st.columns([7, 5])
    with c_left:
        with st.container(border=True):
            render_chart_header(
                "Top 12 Product Categories (80/20 Pareto Curve)",
                "Category GMV (bars) with cumulative revenue share % (navy line) and 80% threshold",
            )
            top12 = pareto_df.head(12)
            fig_par = go.Figure()
            fig_par.add_trace(go.Bar(x=top12["category_label"], y=top12["total_gmv"], name="GMV (R$)", marker_color=PALETTE["primary_blue"]))
            fig_par.add_trace(
                go.Scatter(
                    x=top12["category_label"],
                    y=top12["cumulative_pct"],
                    name="Cumulative %",
                    yaxis="y2",
                    mode="lines+markers",
                    line=dict(color=PALETTE["deep_navy"], width=2.5),
                    marker=dict(size=6, color=PALETTE["deep_navy"]),
                )
            )
            fig_par = apply_olist_plotly_theme(fig_par, height=360, show_legend=True)
            fig_par.update_layout(
                xaxis=dict(tickangle=-35),
                yaxis=dict(title="GMV (R$)"),
                yaxis2=dict(title="Cumulative %", overlaying="y", side="right", range=[0, 105], showgrid=False),
            )
            st.plotly_chart(fig_par, use_container_width=True)

    with c_right:
        with st.container(border=True):
            render_chart_header(
                "Product Weight vs. Freight Burden Matrix",
                "Each bubble is a top category: heavier items drive higher shipping fees",
            )
            items_sub["item_price"] = pd.to_numeric(items_sub["item_price"], errors="coerce").fillna(0.0)
            items_sub["freight_value"] = pd.to_numeric(items_sub["freight_value"], errors="coerce").fillna(0.0)
            prod_slim = df_products[["product_sk", "category_name_en", "weight_g"]].drop_duplicates("product_sk").copy()
            prod_slim["weight_g"] = pd.to_numeric(prod_slim["weight_g"], errors="coerce")

            cat_econ = (
                items_sub.merge(prod_slim, on="product_sk", how="left")
                .dropna(subset=["category_name_en", "weight_g"])
                .groupby("category_name_en", as_index=False)
                .agg(
                    avg_weight_kg=("weight_g", lambda s: s.mean() / 1000.0),
                    avg_freight=("freight_value", "mean"),
                    total_gmv=("item_price", "sum"),
                )
                .sort_values("total_gmv", ascending=False)
                .head(20)
            )
            cat_econ["Category"] = cat_econ["category_name_en"].str.replace("_", " ").str.title()
            fig_scat = px.scatter(
                cat_econ,
                x="avg_weight_kg",
                y="avg_freight",
                size="total_gmv",
                hover_name="Category",
                size_max=34,
                color_discrete_sequence=[PALETTE["secondary_blue"]],
                labels={"avg_weight_kg": "Avg Weight (kg)", "avg_freight": "Avg Freight (R$)", "total_gmv": "Total GMV (R$)"},
            )
            st.plotly_chart(apply_olist_plotly_theme(fig_scat, height=360), use_container_width=True)

    # Row 2: 5:7 Split — B2B Seller Funnel + Channel ROI
    c_f1, c_f2 = st.columns([5, 7])
    with c_f1:
        with st.container(border=True):
            render_chart_header(
                "B2B Seller Onboarding Funnel",
                "Lead drop-off from Marketing Qualified Lead to active marketplace sales",
            )
            active_sellers_count = int(df_leads["is_matched_active_seller"].astype(bool).sum())
            selling_count = int((df_leads["attributed_orders_count"] > 0).sum())
            funnel_df = pd.DataFrame({
                "Stage": ["1. Total MQLs", "2. Closed Deals", "3. Active Sellers", "4. Generating GMV"],
                "Count": [total_mqls, closed_deals, active_sellers_count, selling_count],
            })
            fig_fun = px.funnel(funnel_df, x="Count", y="Stage", color_discrete_sequence=[PALETTE["primary_blue"]])
            st.plotly_chart(apply_olist_plotly_theme(fig_fun, height=310), use_container_width=True)

    with c_f2:
        with st.container(border=True):
            render_chart_header(
                "Acquisition Channel ROI (MQL Origin -> Attributed GMV)",
                "Which marketing channels acquire the highest-grossing sellers",
            )
            leads_orig = df_leads.merge(df_origins, on="origin_sk", how="left")
            leads_orig["origin_label"] = leads_orig["origin_name"].fillna("unknown").str.replace("_", " ").str.title()
            orig_agg = (
                leads_orig.groupby("origin_label", as_index=False)
                .agg(mqls=("mql_id", "nunique"), deals=("is_closed_deal", "sum"), gmv=("attributed_gmv_brl", "sum"))
                .sort_values("gmv", ascending=True)
            )
            fig_orig = px.bar(orig_agg, x="gmv", y="origin_label", orientation="h", text="deals", color_discrete_sequence=[PALETTE["deep_navy"]])
            fig_orig.update_traces(texttemplate="%{text:,} deals", textposition="outside", cliponaxis=False)
            fig_orig.update_layout(xaxis_title="Attributed Seller GMV (R$)", yaxis_title="")
            st.plotly_chart(apply_olist_plotly_theme(fig_orig, height=310), use_container_width=True)