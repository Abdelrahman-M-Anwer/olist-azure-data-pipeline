# E-Commerce Sales and Seller Analytics Platform

**DEPI | Data Engineering Project** · Project proposal · 15 October 2026

> Project proposal and initial requirements using the two Olist datasets

We propose a data engineering platform that combines Olist order data with Olist seller marketing data. It will provide a reliable view of sales, delivery performance and the business activity of sellers acquired through different marketing channels. Historical order events will be replayed to demonstrate near-real-time processing.

## 1. Problem statement

An e-commerce marketplace needs to understand both its sales operations and how it attracts productive sellers. These views are often stored in separate files or systems. Order data shows what was sold and delivered, while marketing data shows how potential sellers contacted the platform and which leads became sellers.

Without a shared data model, analysts must repeatedly clean and join these records. Missing values, different table structures and incorrect joins can produce inconsistent results. For example, joining several order items to several payment records can count the same amount more than once. Separate reports also make it difficult to connect seller acquisition channels to later sales activity.

This project addresses that reporting problem by building a tested pipeline with shared definitions, traceable records and clear data quality checks. It uses public historical data as a case study; it does not claim to describe the current internal systems of Olist.

## 2. Aim and objectives

The aim is to deliver an end-to-end pipeline that turns two related public datasets into trusted analytical tables and useful dashboards.

- Load both Olist datasets through repeatable batch jobs and replay historical order events through a streaming path.
- Preserve original records, clean them and create Bronze, Silver and Gold data layers.
- Connect marketing leads and closed deals to seller sales through verified business keys.
- Report sales, delivery performance, seller acquisition and pipeline health using documented metrics.
- Test duplicates, invalid records, late events and recovery after an interrupted run.

## 3. Business questions

- Which products and sellers generate the highest merchandise value?
- How often are delivered orders late?
- Which seller acquisition channels are associated with active sellers and later sales?
- How long does it take a matched seller to make a first observed sale?
- Is the pipeline current, complete and free of duplicate business records?

## 4. Data sources and integration

### Brazilian E-Commerce Public Dataset by Olist

Approximately 100,000 orders from 2016 to 2018. It includes orders, order items, payments, customers, sellers, products, reviews, category translations and geographic information. The initial implementation will prioritize the tables needed for sales and delivery reporting. Reviews and detailed geography are secondary enrichments. [1]

### Marketing Funnel by Olist

About 8,000 marketing qualified leads that requested contact between June 2017 and June 2018. The qualified leads table describes initial contact and origin. The closed deals table links successful leads to sellers. This is a funnel for acquiring sellers onto the marketplace. [2]

### Connection keys

| Connection | Key and purpose |
|---|---|
| Qualified leads to closed deals | `mql_id` connects a lead with an observed successful deal. |
| Closed deals to seller records | `seller_id` connects acquired sellers to the commerce dataset. |
| Sellers to order items | `seller_id` connects a seller to the products sold in each order. |
| Order items to orders and products | `order_id` and `product_id` provide purchase dates, order status and product context. |

Integration will preserve unmatched leads and sellers using left joins where appropriate. We will report match coverage, check key uniqueness and investigate multiple deals for one seller before assigning a marketing channel. All leads remain in the conversion denominator; only the matched sales cohort supports sales by acquisition channel.

### Time and attribution rules

Sales linked to an acquired seller will be counted only on or after the recorded deal date. We will report each seller cohort and observation period so that older sellers are not automatically treated as better performers simply because they have more time in the dataset. A channel association is descriptive and does not prove that the channel caused the sales.

### Data limits

These sources do not provide a complete customer browsing or shopping cart history, advertising spend, card identifiers or confirmed fraud labels. We will not claim customer cart conversion, marketing return on investment or verified fraud detection. Dataset versions, licenses and attribution requirements will be checked and recorded before redistribution.

## 5. Scope and processing design

### Included work

The core scope includes both datasets, batch ingestion, historical event replay, data cleaning, data quality logs, analytical modeling, SQL access, Power BI reports and recovery tests. The marketing integration is part of the core reporting scope. Source data profiling will confirm which records and dates can support each measure.

### Streaming simulation

A Python producer will replay order creation events and other supported milestones derived from available timestamps. Each message will carry a stable event identifier, order identifier, event type, original source time, replay time, ingestion time and schema version. The producer will use a controlled replay speed. Synthetic error scenarios will be flagged and kept distinguishable from historical observations.

Historical backfill and replay will use a documented cutoff or separate run namespaces to prevent counting the same order twice. Replay is a demonstration of streaming processing, not a live connection to Olist. Future delivery information will not be exposed to a simulated earlier purchase event.

| Stage | Planned work |
|---|---|
| Ingestion | Batch files enter ADLS Gen2. Python sends replay events to Azure Event Hubs. |
| Bronze | Store original payloads and source metadata, including records that cannot be parsed. |
| Silver | Use Databricks and PySpark to validate schemas, normalize types, remove duplicates and quarantine invalid records. Store clean Delta tables. |
| Gold | Build separate facts, shared dimensions and aggregates for sales, delivery, seller acquisition and pipeline health. |
| Serving | Use Synapse Serverless SQL for a compatible Gold serving representation and connect Power BI. Validate Delta compatibility in an early integration test. |

### Technology and operational choices

The proposed stack is Azure ADLS Gen2, Event Hubs, Azure Databricks, PySpark, Delta Lake, Synapse Serverless SQL, Power BI, Python, SQL and GitHub. A small early test will confirm subscription access, runtime compatibility and reporting refresh options. If direct Delta access is incompatible, publish controlled Parquet serving snapshots with a visible update time. Batch jobs will have a dependency schedule; streaming jobs will use durable checkpoints.

Power BI refresh depends on the connection mode and available capacity. Processing latency and dashboard freshness will be measured separately. Live updates every second are not assumed. Local development and small cloud test sessions will limit unnecessary resource usage.

### Optional work and exclusions

Rule-based operational or risk alerts may be added after the core pipeline passes testing. A full storefront, payment gateway, recommendation engine, trained fraud model and multi-marketplace integration are outside the core scope.

## 6. Data model and analytical outputs

| Table | Meaning of one row |
|---|---|
| FactOrder | One order, with order-level amounts derived through controlled aggregation. |
| FactOrderItem | One order item identified by `order_id` and `order_item_id`. |
| FactPayment | One payment record using its documented source key. |
| FactOrderEvent | One replayed milestone event with a stable `event_id`. |
| FactMarketingLead | One marketing qualified lead with its observed deal outcome. |
| Dimensions | Customer, product, seller, acquisition origin and date context; final keys are defined during design. |

Order items and payments will be aggregated separately before any order-level join. Customer repeat behavior will use the appropriate stable customer identity, rather than assuming that every `customer_id` represents a different person. Seller acquisition relationships will be resolved before sales are grouped by origin.

### Dashboard pages

| Page | Measures and views |
|---|---|
| Sales | Distinct orders, item merchandise value, average order value, top categories and seller performance. |
| Delivery and operations | Delivery duration, late delivery rate, cancellations and order status distribution. |
| Seller acquisition | Leads and observed closed deals by origin, observed conversion rate, matched seller coverage, active sellers and sales after acquisition. |
| Pipeline health | Input, accepted and rejected counts, duplicate counts, processing lag, last successful run and serving freshness. |

### Metric definitions

- **Merchandise value:** the sum of item prices for the documented eligible order statuses, excluding freight. It represents merchandise sold through the marketplace, not platform commission revenue.
- **Average order value:** eligible merchandise value divided by distinct eligible orders. All financial views will state the source currency and status filters.
- **Observed lead conversion:** distinct leads with a recorded closed deal divided by distinct qualified leads in the selected cohort. A missing closed deal means no successful deal is observed in this extract; it does not prove a final lost deal.
- **Late delivery rate:** uses delivered orders with valid actual and estimated delivery dates.
- **Acquisition sales:** restricted to matched sellers and the stated post-deal observation window.

### Stakeholders and user stories

- As a **sales manager**, I want consistent sales measures so I can compare products and sellers.
- As a **marketing analyst**, I want to connect seller acquisition origins to later activity so I can compare observed seller cohorts.
- As an **operations analyst**, I want delivery measures so I can identify service problems.
- As a **data engineer**, I want rejection logs and recovery tests so I can explain and repair pipeline failures.

## 7. Initial requirements and validation

### Functional requirements

The system shall load both datasets, replay supported order events, retain raw records, validate and clean incoming data, record rejected records with reasons, connect marketing and commerce data through verified keys, create analytical facts and dimensions, expose reporting tables and show the four dashboard pages. It shall record run status and support safe reruns.

### Non-functional requirements

The system shall keep credentials out of source control, use suitable access permissions, preserve source traceability and store durable checkpoints. It shall use configurable paths and parameters, documented dependencies and reproducible execution steps. The interface shall show refresh time and use readable charts and labels.

### Proposed acceptance targets

| Proposed acceptance target | Evidence |
|---|---|
| No duplicate business records after replay or retry | Compare unique keys and analytical totals before and after a controlled retry. |
| Complete accounting of the fixed test input | Reconcile source identifiers with accepted, rejected and duplicate classifications after processing finishes. |
| Correct financial measures | Match Gold totals to an independent reference calculation using identical filters and currency. |
| Streaming latency target | Aim for p95 producer send to Gold availability within 30 seconds at 10 events per second for a 15-minute cloud test. Record actual results and configuration. |
| Successful recovery | Interrupt and restart a job on a fixed input; confirm no unexplained missing or repeated business records. |
| Transparent marketing integration | Publish match coverage, unmatched counts, attribution rules and date filters. |

These are planned acceptance targets, not completed test results. Dashboard refresh is measured separately from the streaming latency target.

### Key risks and responses

Cloud access and cost will be checked during the first technical trial. Integration mismatches will be retained and reported rather than hidden. Checkpoints and idempotent writes will control replay duplication. Watermark and late event rules will be tested. A serving compatibility test will prevent a late Synapse or Power BI integration failure. Optional alerts will not delay core delivery.

### Deliverables and references

Deliverables are the source repository, planning and requirements documents, design diagrams and schemas, executable pipeline code, data dictionary, dashboards, test evidence, technical documentation, user guide and final presentation. The accompanying weekly plan follows the DEPI submission dates.

**References**

1. Olist. *Brazilian E-Commerce Public Dataset.* <https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce>
2. Olist. *Marketing Funnel by Olist.* <https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist>
3. Project Documentation Guidelines. Supplied DEPI project brief. Dataset descriptions checked on 15 October 2026.
