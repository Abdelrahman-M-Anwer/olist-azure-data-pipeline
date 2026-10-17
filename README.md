# Data Vortex Pulse

**E-Commerce Sales and Seller Analytics Platform**

**DEPI | Data Engineering Project**

A data engineering platform that combines Olist order data with Olist seller marketing data, giving a reliable view of sales, delivery performance and the activity of sellers acquired through different marketing channels. Historical order events are replayed to demonstrate near-real-time processing.

> This project uses public historical data as a case study. It does not describe the current internal systems of Olist.

## Data Sources

- [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)
- [Marketing Funnel by Olist](https://www.kaggle.com/datasets/olistbr/marketing-funnel-olist)

Raw data files are **not** stored in this repository. Download them from Kaggle and check each dataset's license before redistribution.

## Architecture

| Stage | Description |
|---|---|
| Ingestion | Batch files into ADLS Gen2; a Python producer replays order events to Azure Event Hubs |
| Bronze | Original payloads and source metadata, including unparseable records |
| Silver | Validated, de-duplicated Delta tables built with Databricks and PySpark; invalid records quarantined |
| Gold | Facts, dimensions and aggregates for sales, delivery, seller acquisition and pipeline health |
| Serving | Synapse Serverless SQL and Power BI (four dashboard pages) |

**Stack:** Azure ADLS Gen2, Event Hubs, Azure Databricks, PySpark, Delta Lake, Synapse Serverless SQL, Power BI, Python, SQL, GitHub.

## Documentation

| Document | Description |
|---|---|
| [Project Proposal](docs/project-proposal.md) | Problem statement, objectives, data sources, scope, data model, requirements and risks |
| [Weekly Project Plan](docs/weekly-project-plan.md) | Delivery schedule from 15 October to 4 December 2026 |

## Submission Milestones

| Deadline | Submission |
|---|---|
| 16 October 2026 | Project Planning and Management, Literature Review and Requirements Gathering |
| 6 November 2026 | System Analysis and Design |
| 30 November 2026 | Implementation including source code and execution |
| 4 December 2026 | Final Presentation, Testing and Reports |

## Repository Structure

```
.
├── README.md
├── .gitignore
└── docs/
    ├── project-proposal.md
    └── weekly-project-plan.md
```

More folders (e.g. `src/`, `notebooks/`, `tests/`) will be added as implementation progresses.

## Security

Credentials, keys and connection strings must **never** be committed. Use environment variables or a secret store, and keep local config in `.env` (ignored by Git).
