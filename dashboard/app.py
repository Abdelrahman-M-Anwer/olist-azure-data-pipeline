import streamlit as st
from config.settings import DATA_SOURCE_MODE, STORAGE_ACCOUNT
from components.ui import inject_olist_css, render_sidebar_brand
from views import (
    page_live,
    page_sales,
    page_customer_product,
    page_delivery_payments,
)

st.set_page_config(
    page_title="Olist E-Commerce Analytics | DEPI Capstone",
    page_icon="🔵",
    layout="wide",
    initial_sidebar_state="expanded",
)

inject_olist_css()

with st.sidebar:
    render_sidebar_brand()
    st.markdown("---")
    selected_page = st.radio(
        "ANALYTICS VIEWS",
        options=[
            "1. Live Operations",
            "2. Sales Overview",
            "3. Customer & Product Insights",
            "4. Delivery & Payments",
        ],
        label_visibility="visible",
    )
    st.markdown("---")
    st.markdown(
        f"""
        <div style="font-size:0.76rem; color:#696D8C; line-height:1.5;">
            <strong>Pipeline Architecture</strong><br>
            • Event Hubs: <code>olist-orders-stream</code><br>
            • Storage: <code>{STORAGE_ACCOUNT}</code><br>
            • Mode: <code>{DATA_SOURCE_MODE.upper()}</code><br>
            • Medallion: Bronze Stream + Gold Star
        </div>
        """,
        unsafe_allow_html=True,
    )

if selected_page == "1. Live Operations":
    page_live.render()
elif selected_page == "2. Sales Overview":
    page_sales.render()
elif selected_page == "3. Customer & Product Insights":
    page_customer_product.render()
elif selected_page == "4. Delivery & Payments":
    page_delivery_payments.render()