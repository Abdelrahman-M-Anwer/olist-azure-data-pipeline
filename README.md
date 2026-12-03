# Olist End-to-End Azure Data Engineering Pipeline (DEPI Capstone Project)

![Azure](https://img.shields.io/badge/Microsoft_Azure-0089D6?style=for-the-badge&logo=microsoft-azure&logoColor=white)
![Databricks](https://img.shields.io/badge/Azure_Databricks-FF3621?style=for-the-badge&logo=databricks&logoColor=white)
![Apache Spark](https://img.shields.io/badge/Apache_Spark-E25A1C?style=for-the-badge&logo=apachespark&logoColor=white)
![Azure Synapse](https://img.shields.io/badge/Azure_Synapse-0078D4?style=for-the-badge&logo=microsoft-azure&logoColor=white)
![Power BI](https://img.shields.io/badge/Power_BI-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)

## 1. Project Overview & Business Problem
Modern e-commerce platforms require unified visibility across both **live operational order streams** and **historical business performance** to prevent delivery bottlenecks, monitor revenue velocity, and optimize seller acquisition.

This project implements a **production-grade, end-to-end Cloud Data Engineering pipeline** on **Microsoft Azure** utilizing the **Medallion Lakehouse Architecture (Bronze, Silver, Gold)**. It integrates **real-time streaming ingestion** with **historical batch processing** (including the Olist Marketing & Seller Funnel) and serves analytics via **Azure Synapse Analytics** into a **hybrid Power BI dashboard** featuring both real-time monitoring and historical analytical views.

---

## 2. System Architecture

![System Architecture](docs/images/01_architecture_diagram.png)

### End-to-End Data Flow
1. **Data Sources & Ingestion (`streaming/`):**
   * **Real-Time Stream:** A containerized Python event simulator (`producer.py`) streams live customer order JSON payloads into **Azure Event Hubs** (`olist-orders-stream`).
   * **Historical Batch:** Raw Olist e-commerce CSV datasets (Orders, Customers, Sellers, Products, Payments, Reviews, and Marketing Funnel MQLs/Closed Deals) are landed into **Azure Data Lake Storage Gen2 (ADLS)**.
2. **Bronze Layer (`notebooks/01_bronze_streaming.ipynb`):**
   * **Azure Databricks** consumes live events via **Spark Structured Streaming** (Kafka-compatible endpoint) and writes append-only raw **Delta Lake** tables to ADLS (`bronze` container) with fault-tolerant checkpointing.
3. **Silver Layer (`notebooks/02_silver_cleaning.ipynb`):**
   * PySpark pipelines handle null values, enforce strict data types, deduplicate records, standardize timestamps, and enrich seller profiles by joining the **Marketing Qualified Leads (MQL)** and **Closed Deals** funnel datasets.
4. **Gold Layer (`notebooks/03_gold_modeling.ipynb`):**
   * Curated datasets are modeled into a dimensional **Star Schema** optimized for analytical queries (`Fact_Orders`, `Dim_Customers`, `Dim_Sellers`, `Dim_Products`, `Dim_Date`).
5. **Serving & Hybrid BI (`sql/` & `powerbi/`):**
   * **Azure Synapse Analytics** exposes the Gold Delta tables via SQL views/external tables to enable live connectivity.
   * **Power BI** connects to the serving layer to deliver a multi-page report combining a **Live Real-Time Orders Monitoring** page with **Historical Analytical** pages.

---

## 3. Proof of Execution & Data Modeling

### Live Streaming Ingestion (Databricks Bronze Layer)
*Verification of Spark Structured Streaming ingesting 1,859 live JSON events from Azure Event Hubs into ADLS Gen2 Delta tables:*
![Bronze Streaming Proof](docs/images/02_bronze_streaming_proof.png)

### Dimensional Star Schema (Power BI Model View)
*Star schema relationships connecting `Fact_Orders` with customer, seller, product, and date dimensions:*
![Power BI Star Schema](docs/images/03_powerbi_star_schema.png)

### Power BI Hybrid Dashboards
*Interactive reporting spanning Real-Time Order Monitoring and Historical Business Analytics:*
![Live Dashboard Overview](docs/images/04_dashboard_live_overview.png)
![Historical Analytics](docs/images/05_dashboard_historical_analytics.png)

---

## 4. Key Business KPIs & Insights Delivered
* **Live Operational Monitoring:** Real-time order throughput, live revenue counter, and instant regional order tracking.
* **Historical Revenue & Order Velocity:** Gross Merchandise Value (GMV), Average Order Value (AOV), and seasonal sales trends by state and product category.
* **Logistics & SLA Performance:** On-time vs. delayed delivery rates, shipping lead times, and the impact of delivery delays on customer review scores.
* **Seller Acquisition Funnel:** Conversion rates from Marketing Qualified Leads (MQLs) to Closed Deals, time-to-close by business segment, and revenue contribution of newly onboarded sellers.

---

## 5. How to Run the Pipeline Locally

### Prerequisites
* Python 3.9+ or Docker Desktop
* Active Azure Subscription with **Event Hubs**, **ADLS Gen2**, **Databricks**, and **Synapse Analytics**

### Step 1: Clone & Configure Environment
```bash
git clone https://github.com/Abdelrahman-M-Anwer/olist-azure-data-pipeline.git
cd olist-azure-data-pipeline
cp .env.example .env
```
Open `.env` and populate your Azure Event Hubs SAS connection string and hub name (`olist-orders-stream`).

### Step 2: Run the Streaming Producer
**Option A — Using Python:**
```bash
pip install -r requirements.txt
cd streaming
python producer.py
```

**Option B — Using Docker:**
```bash
cd streaming
docker-compose up --build
```

### Step 3: Execute Databricks & Synapse Pipelines
1. Import the notebooks from `notebooks/` into **Azure Databricks** and run `01_bronze_streaming.ipynb`, `02_silver_cleaning.ipynb`, and `03_gold_modeling.ipynb` sequentially.
2. Execute `sql/synapse_gold_views.sql` in **Azure Synapse Analytics** to expose the Gold Star Schema views.
3. Open `powerbi/olist_executive_dashboard.pbix` in **Power BI Desktop** and refresh data connections.

---

## 6. Project Team & Acknowledgments
Developed by **Team 5** as part of the **Digital Egypt Pioneers Initiative (DEPI) — Data Engineering Track**:
* **Tasneem** — Real-Time Streaming Ingestion (Event Hubs/Producer) & Databricks Medallion Pipeline
* **Abdelrahman Anwar** — Repository Management, Cloud Architecture & Technical Documentation
* **Mohamed Hossam** — Data Engineering & Pipeline Integration
* **Abdelrahman** — Data Modeling & Analytics
* **Belal El-Mokhtar** — Serving Layer & BI Analytics

*Dataset Source: [Brazilian E-Commerce Public Dataset by Olist (Kaggle)](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) & [Marketing Funnel by Olist](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist).*
---
