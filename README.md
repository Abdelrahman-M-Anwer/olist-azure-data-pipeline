# Olist End-to-End Azure Data Engineering Pipeline (DEPI Capstone Project)

![Azure](https://img.shields.io/badge/Microsoft_Azure-0089D6?style=for-the-badge&logo=microsoft-azure&logoColor=white)
![Databricks](https://img.shields.io/badge/Azure_Databricks-FF3621?style=for-the-badge&logo=databricks&logoColor=white)
![Apache Spark](https://img.shields.io/badge/Apache_Spark-E25A1C?style=for-the-badge&logo=apachespark&logoColor=white)
![Delta Lake](https://img.shields.io/badge/Delta_Lake-003366?style=for-the-badge&logo=databricks&logoColor=white)
![Azure Synapse](https://img.shields.io/badge/Azure_Synapse-0078D4?style=for-the-badge&logo=microsoft-azure&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)

## 1. Project Overview & Business Problem
Modern e-commerce platforms require unified visibility across both **live operational order streams** and **historical business performance** to prevent delivery bottlenecks, monitor revenue velocity, and optimize seller acquisition.

This project implements a **production-grade, end-to-end Cloud Data Engineering pipeline** on **Microsoft Azure** utilizing a **Hybrid Medallion Lakehouse Architecture (Bronze, Silver, Gold)**. It integrates **real-time order-lifecycle event streaming** with **historical batch processing** (including the Olist Marketing & Seller Funnel), serves curated dimensional tables via **Azure Synapse Analytics Serverless SQL**, and powers a **4-chapter interactive Streamlit Executive Dashboard** combining real-time operational monitoring with historical business intelligence.

---

## 2. System Architecture

![System Architecture](docs/images/01_architecture_diagram.jpeg)

### End-to-End Data Flow
1. **Data Sources & Real-Time Ingestion (`streaming/`):**
   - **Real-Time Stream:** A containerized Python event simulator (`streaming/producer.py`) generates live order-lifecycle events (`ORDER_PURCHASED`, `ORDER_APPROVED`, `ORDER_SHIPPED`, `ORDER_DELIVERED`) with schema metadata and streams JSON payloads into **Azure Event Hubs** (`olist-orders-stream`).
   - **Historical Batch:** Raw Olist e-commerce CSV datasets (Orders, Customers, Sellers, Products, Payments, Reviews, and Marketing Funnel MQLs/Closed Deals) are landed into **Azure Data Lake Storage Gen2 (ADLS)** (`olistdatalakedepi26`).
2. **Bronze Layer (`notebooks/01_bronze_streaming.ipynb`):**
   - **Azure Databricks** consumes live events via **Spark Structured Streaming** and writes append-only raw **Delta Lake** tables (`bronze/orders_stream`) to ADLS Gen2 with fault-tolerant checkpointing.
3. **Silver Layer (`notebooks/02_silver_cleaning.ipynb`):**
   - PySpark pipelines enforce strict schemas, deduplicate records, standardize timestamps, map English product categories, and enrich seller profiles by joining **Marketing Qualified Leads (MQL)** and **Closed Deals** funnel datasets.
4. **Gold Layer (`notebooks/03_gold_modeling_fixed.ipynb`):**
   - Curated datasets are modeled into a **Star / Constellation Schema** with deterministic Surrogate Keys (`xxhash64`) and automated financial reconciliation and pipeline health checks.
5. **Serverless SQL Serving (`sql/synapse_gold_views.sql`):**
   - **Azure Synapse Analytics** (`olist_gold_db`) exposes all Gold Delta Lake tables via zero-copy `OPENROWSET` SQL views for BI and ad-hoc SQL consumption.
6. **Hybrid Executive Dashboard (`dashboard/app.py`):**
   - A **4-chapter Streamlit web application** reading live streaming micro-batches directly from Bronze Delta tables alongside historical Star Schema KPIs.

---

## 3. Gold Layer Data Model (Star / Constellation Schema)

*Dimensional Star / Constellation Schema connecting fact tables (`vw_fact_orders`, `vw_fact_order_items`, `vw_fact_payments`, `vw_fact_order_events`, `vw_fact_marketing_leads`) with conformed dimensions and governance audit views:*

![Gold Star Schema](docs/images/03_star_schema.jpeg)

```mermaid
erDiagram
    FACT_ORDERS ||--o{ FACT_ORDER_ITEMS : "1:N (order_id)"
    FACT_ORDERS ||--o{ FACT_PAYMENTS : "1:N (order_id)"
    FACT_ORDERS ||--o{ FACT_ORDER_EVENTS : "1:N (order_id)"
    DIM_CUSTOMER ||--o{ FACT_ORDERS : "1:N (customer_sk)"
    DIM_DATE ||--o{ FACT_ORDERS : "1:N (purchase_date_sk)"
    DIM_PRODUCT ||--o{ FACT_ORDER_ITEMS : "1:N (product_sk)"
    DIM_SELLER ||--o{ FACT_ORDER_ITEMS : "1:N (seller_sk)"
    DIM_ACQUISITION_ORIGIN ||--o{ FACT_MARKETING_LEADS : "1:N (origin_sk)"
    DIM_SELLER ||--o| FACT_MARKETING_LEADS : "1:0..1 (seller_sk)"
```

| Gold Delta Table | Synapse SQL View (`olist_gold_db`) | Type | Grain | Primary Key | Foreign Keys |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `fact_orders` | `vw_fact_orders` | Fact | Unique Order | `order_id` | `customer_sk`, `purchase_date_sk`, `delivered_date_sk` |
| `fact_order_items` | `vw_fact_order_items` | Fact | Order Line Item | `(order_id, order_item_id)` | `customer_sk`, `product_sk`, `seller_sk`, `purchase_date_sk` |
| `fact_payments` | `vw_fact_payments` | Fact | Payment Installment | `(order_id, payment_sequential)` | `order_id`, `customer_sk` |
| `fact_marketing_leads` | `vw_fact_marketing_leads` | Fact | B2B Seller Lead | `mql_id` | `origin_sk`, `seller_sk` |
| `fact_order_events` | `vw_fact_order_events` | Fact | Streaming Event | `event_id` | `order_id`, `event_date_sk` |
| `dim_customer` | `vw_dim_customer` | Dimension | Customer Order Key | `customer_sk` | — |
| `dim_product` | `vw_dim_product` | Dimension | Marketplace SKU | `product_sk` | — |
| `dim_seller` | `vw_dim_seller` | Dimension | Registered Seller | `seller_sk` | — |
| `dim_acquisition_origin` | `vw_dim_acquisition_origin` | Dimension | Lead Channel | `origin_sk` | — |
| `dim_date` | `vw_dim_date` | Dimension | Calendar Day | `date_sk` | — |
| `pipeline_health_aggregate` | `vw_pipeline_health_aggregate` | Governance | Batch Run Summary | `(table_name, date_sk)` | `date_sk` |
| `financial_reconciliation_audit` | `vw_financial_reconciliation_audit` | Governance | Metric Audit Check | `metric_name` | — |

---

## 4. Proof of Execution & Hybrid Dashboards

### A. Live Streaming Ingestion (Databricks Bronze Layer)
*Verification of Spark Structured Streaming ingesting 1,859 live JSON events from Azure Event Hubs into ADLS Gen2 Delta tables (`bronze/orders_stream`):*

![Bronze Streaming Proof](docs/images/02_bronze_streaming_proof.png)

### B. Serverless SQL Serving (Azure Synapse Analytics)
*Zero-copy `OPENROWSET` SQL views querying Gold Delta Lake tables inside `olist_gold_db`:*

![Synapse SQL Views](docs/images/04_synapse_sql_views.png)

### C. Streamlit Executive Dashboard (4 Analytical Chapters)

#### Chapter 01 — Live Operations (Event Hubs & Bronze Stream Monitor)
*Real-time ingestion health (`1,859` raw JSON events across `543` live orders), median Producer-to-EventHub transit latency, and live order milestone progression:*

![Dashboard Live Operations](docs/images/05_dashboard_live.png)

#### Chapter 02 — Executive Sales & Brazilian Market Footprint
*Order-grain reconciled GMV (`R$ 15.82M` across `99,275` orders), interactive Brazil state choropleth map, November 2017 Black Friday surge analysis, and single vs. repeat buyer retention breakdown (`3.12%` repeat rate):*

![Dashboard Sales Overview](docs/images/06_dashboard_overview.png)

#### Chapter 03 — Customer & Product Insights (80/20 Pareto & B2B Seller Funnel)
*80/20 product category Pareto revenue concentration, weight vs. freight burden matrix, and B2B Marketing Qualified Lead (MQL) to closed-seller conversion funnel:*

![Dashboard Customer & Product Insights](docs/images/07_dashboard_insights.png)

#### Chapter 04 — Delivery SLA & Payment Behavior
*Delivery delay review score cliff, customer rating polarity, and credit card installment ticket dynamics:*

![Dashboard Delivery & Payments](docs/images/08_dashboard_delivery.png)

---

## 5. Repository Structure

```text
olist-azure-data-pipeline/
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
├── dashboard/
│   ├── .streamlit/
│   │   └── config.toml
│   ├── assets/
│   │   ├── logo/
│   │   │   └── olist_logo.png
│   │   └── styles/
│   │       └── olist.css
│   ├── components/
│   │   └── ui.py
│   ├── config/
│   │   └── settings.py
│   ├── services/
│   │   ├── analytics.py
│   │   └── data_loader.py
│   ├── views/
│   │   ├── page_live.py
│   │   ├── page_sales.py
│   │   ├── page_customer_product.py
│   │   └── page_delivery_payments.py
│   └── app.py
├── docs/
│   ├── images/
│   │   ├── 01_architecture_diagram.jpeg
│   │   ├── 02_bronze_streaming_proof.png
│   │   ├── 03_star_schema.jpeg
│   │   ├── 04_synapse_sql_views.png
│   │   ├── 05_dashboard_live.png
│   │   ├── 06_dashboard_overview.png
│   │   ├── 07_dashboard_insights.png
│   │   └── 08_dashboard_delivery.png
│   ├── pdf/
│   │   ├── Project_Proposal.pdf
│   │   └── Weekly_Project_Plan.pdf
│   ├── project-proposal.md
│   └── weekly-project-plan.md
├── notebooks/
│   ├── 01_bronze_streaming.ipynb
│   ├── 02_silver_cleaning.ipynb
│   └── 03_gold_modeling_fixed.ipynb
├── sql/
│   └── synapse_gold_views.sql
└── streaming/
    ├── Dockerfile
    ├── docker-compose.yml
    └── producer.py
```

---

## 6. How to Run the Pipeline Locally

### Prerequisites
- Python 3.9+ or Docker Desktop
- Active Azure Subscription with **Event Hubs**, **ADLS Gen2**, **Databricks**, and **Synapse Analytics**

### Step 1: Clone & Configure Environment
```bash
git clone https://github.com/Abdelrahman-M-Anwer/olist-azure-data-pipeline.git
cd olist-azure-data-pipeline
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```
Open `.env` and populate your Azure Event Hubs SAS connection string (`EVENT_HUB_CONN_STR`), hub name (`olist-orders-stream`), and ADLS Gen2 credentials.

### Step 2: Run the Live Streaming Producer
**Option A — Using Python:**
```bash
python streaming/producer.py
```

**Option B — Using Docker:**
```bash
cd streaming
docker-compose up --build
```

### Step 3: Execute Databricks & Synapse Pipelines
1. Import the notebooks from `notebooks/` into **Azure Databricks** and run `01_bronze_streaming.ipynb`, `02_silver_cleaning.ipynb`, and `03_gold_modeling_fixed.ipynb` sequentially.
2. Execute `sql/synapse_gold_views.sql` in **Azure Synapse Analytics** (`Built-in` serverless SQL pool) to initialize `olist_gold_db` and expose the Gold Star Schema views.

### Step 4: Launch the Streamlit Executive Dashboard
```bash
streamlit run dashboard/app.py
```

---

## 7. Project Team & Acknowledgments
Developed by **Team 5** as part of the **Digital Egypt Pioneers Initiative (DEPI) — Microsoft Data Engineering Track**:
- **Tasneem Saleh** — Real-Time Streaming Ingestion (Event Hubs/Producer), Databricks Medallion Pipeline & Streamlit Executive Dashboard
- **Abdelrahman Mahmoud** — Repository Management, Cloud Architecture & Technical Documentation
- **Mohamed Hossam** — Data Engineering & Pipeline Integration
- **Abdelrahman Mazen** — Data Modeling & Analytics
- **Belal Mohamed Ahmed** — Serving Layer & BI Analytics

*Dataset Source: [Brazilian E-Commerce Public Dataset by Olist (Kaggle)](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) & [Marketing Funnel by Olist](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist).*
