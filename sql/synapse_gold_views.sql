-- ============================================================================
-- Azure Synapse Analytics Serverless SQL Views for Olist Gold Layer
-- Database: olist_gold_db
-- Storage:  Azure Data Lake Storage Gen2 (Delta Lake Format)
-- ============================================================================

IF NOT EXISTS (SELECT * FROM sys.databases WHERE name = 'olist_gold_db')
BEGIN
    CREATE DATABASE olist_gold_db;
END
GO

USE olist_gold_db;
GO

-- ============================================================================
-- 1. Dimension Views
-- ============================================================================

CREATE OR ALTER VIEW vw_dim_customer AS
SELECT * FROM OPENROWSET(
    BULK 'https://olistdatalakedepi26.dfs.core.windows.net/gold/dim_customer/',
    FORMAT = 'DELTA'
) AS rows;
GO

CREATE OR ALTER VIEW vw_dim_product AS
SELECT * FROM OPENROWSET(
    BULK 'https://olistdatalakedepi26.dfs.core.windows.net/gold/dim_product/',
    FORMAT = 'DELTA'
) AS rows;
GO

CREATE OR ALTER VIEW vw_dim_seller AS
SELECT * FROM OPENROWSET(
    BULK 'https://olistdatalakedepi26.dfs.core.windows.net/gold/dim_seller/',
    FORMAT = 'DELTA'
) AS rows;
GO

CREATE OR ALTER VIEW vw_dim_acquisition_origin AS
SELECT * FROM OPENROWSET(
    BULK 'https://olistdatalakedepi26.dfs.core.windows.net/gold/dim_acquisition_origin/',
    FORMAT = 'DELTA'
) AS rows;
GO

CREATE OR ALTER VIEW vw_dim_date AS
SELECT * FROM OPENROWSET(
    BULK 'https://olistdatalakedepi26.dfs.core.windows.net/gold/dim_date/',
    FORMAT = 'DELTA'
) AS rows;
GO

-- ============================================================================
-- 2. Fact Views
-- ============================================================================

CREATE OR ALTER VIEW vw_fact_orders AS
SELECT * FROM OPENROWSET(
    BULK 'https://olistdatalakedepi26.dfs.core.windows.net/gold/fact_orders/',
    FORMAT = 'DELTA'
) AS rows;
GO

CREATE OR ALTER VIEW vw_fact_order_items AS
SELECT * FROM OPENROWSET(
    BULK 'https://olistdatalakedepi26.dfs.core.windows.net/gold/fact_order_items/',
    FORMAT = 'DELTA'
) AS rows;
GO

CREATE OR ALTER VIEW vw_fact_payments AS
SELECT * FROM OPENROWSET(
    BULK 'https://olistdatalakedepi26.dfs.core.windows.net/gold/fact_payments/',
    FORMAT = 'DELTA'
) AS rows;
GO

CREATE OR ALTER VIEW vw_fact_order_events AS
SELECT * FROM OPENROWSET(
    BULK 'https://olistdatalakedepi26.dfs.core.windows.net/gold/fact_order_events/',
    FORMAT = 'DELTA'
) AS rows;
GO

CREATE OR ALTER VIEW vw_fact_marketing_leads AS
SELECT * FROM OPENROWSET(
    BULK 'https://olistdatalakedepi26.dfs.core.windows.net/gold/fact_marketing_leads/',
    FORMAT = 'DELTA'
) AS rows;
GO

-- ============================================================================
-- 3. Pipeline Governance & Financial Audit Views
-- ============================================================================

CREATE OR ALTER VIEW vw_pipeline_health_aggregate AS
SELECT * FROM OPENROWSET(
    BULK 'https://olistdatalakedepi26.dfs.core.windows.net/gold/pipeline_health_aggregate/',
    FORMAT = 'DELTA'
) AS rows;
GO

CREATE OR ALTER VIEW vw_financial_reconciliation_audit AS
SELECT * FROM OPENROWSET(
    BULK 'https://olistdatalakedepi26.dfs.core.windows.net/gold/financial_reconciliation_audit/',
    FORMAT = 'DELTA'
) AS rows;
GO
