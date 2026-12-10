# Azure Data Engineering Project: World Bank Lakehouse

End-to-End Data Engineering pipeline built using **Azure** and **Databricks**, following modern cloud architecture principles (**Medallion Architecture**) and rigorous cost optimization strategies (*FinOps*), paired with executive **Power BI** and **Streamlit** analytical layers.

---

## 🏗️ 1. Architecture & Core Components

This project simulates a corporate analytical ingestion, processing, and serving platform utilizing the public **World Bank API (v2)** (`1960–2025`, `217 economies`).

* **Orchestration:** Azure Data Factory (ADF) V2 (metadata-driven dynamic pagination flows).
* **Storage (Data Lake):** Azure Data Lake Storage (ADLS) Gen2 (`Standard / LRS`) with *Hierarchical Namespace* enabled, organized into `bronze`, `silver`, and `gold` containers.
* **Processing & Transformation:** Databricks (Serverless Compute / Unity Catalog) running PySpark and Delta Lake.
* **Analytics & BI:** Power BI Desktop and an interactive Python/Streamlit web application consuming curated Gold Parquet datasets with a unified dark theme.
* **Security & Governance:** Passwordless authentication between ADF and ADLS Gen2 via **System-Assigned Managed Identity** (RBAC `Storage Blob Data Contributor`), and secret-free notebook execution via environment variables and Databricks Widgets (`os.getenv` + `dbutils.widgets`).

<!-- ![Architecture Diagram](assets/architecture-diagram.png) -->

---

## 📊 2. Pipeline Strategy (Medallion Architecture)

### 📥 Bronze Layer (Raw)
Fidelity storage for raw JSON payloads collected directly from the REST API, applying distinct storage patterns based on data volatility to prevent the *Small Files Problem*:
1. **Fact / Time-Series Data (`population` — `SP.POP.TOTL`):** Organized under **Hive-style partitioning** (`bronze/world-bank/.../year=YYYY/month=MM/day=DD/`) to enable query *Partition Pruning*.
2. **Dimension Data (`countries`):** Organized under a **Landing Folder** pattern (`bronze/world-bank/.../YYYY-MM-DD/page_N.json`), delegating file consolidation and schema parsing to Spark.

### 🧹 Silver Layer (Refined)
* Multi-file JSON/NDJSON ingestion, struct flattening, strong typing, and null filtering.
* Explicit deduplication (`.dropDuplicates(["country_code", "year"])`) to guarantee pipeline idempotency.
* Business rule enforcement: filtering out macro-economic aggregates (`region_name != "Aggregates"`) in the country dimension to prevent *double-counting* in downstream aggregations.
* Persistence as ACID-compliant **Delta Lake** tables (`silver.worldbank_countries` and `silver.worldbank_population`).

### 🏆 Gold Layer (Analytic / Serving)
* Relational join between Fact and Dimension Delta tables.
* Analytical enrichment using PySpark **Window Functions** (`lag`) to compute Year-over-Year (`yoy_growth_percentage`) population growth.
* Serving curated analytical datasets (`gold.population_analytics`) persisted in Delta and Parquet formats for BI consumption.

---

## 💡 3. Technical Highlights & Engineering Decisions

* **Dynamic REST API Pagination:** Upfront ADF *Web Activity* (retrieving the full historical series) dynamically extracts total pages to drive a parameterized *ForEach* loop.
* **Serverless Compatibility:** Bypassing legacy Hadoop cluster properties restricted in Serverless environments by using Azure Blob REST APIs with short-lived, least-privilege SAS tokens injected at runtime.
* **ANSI Mode Resilience:** Safe PySpark casting preventing pipeline failures on empty coordinate strings.
* **FinOps by Design:** Centralized provisioning under a single Resource Group using `Standard/LRS` storage and serverless on-demand compute to maintain near-zero cloud spend.

---

## 📈 4. Analytical Layers — Power BI & Streamlit

### Power BI Dashboard (v1)
The Gold layer Parquet output (`population_analytics.parquet`) powers a 4-page interactive Power BI report (`16:9`, `1600 × 900`, custom dark theme `Theme.json`), complemented by auxiliary custom tooltip pages (economy details and data source attribution).

#### Report Pages
1. **Global Population Analytics:** Executive overview featuring *Total Population*, *Global Population Growth Rate*, *Economies Analyzed*, *Largest Region Share*, *Top 10 Economies by Population*, a dynamic *Population Distribution* breakdown (*Field Parameter* switching between `Current Income Group` and `Current Region`), and an Azure Maps choropleth distribution.

### Streamlit Web Application
An alternative Python-native interactive dashboard built with **Streamlit** and **Plotly** consuming the exact same Gold Parquet artifact (`population_analytics.parquet`), demonstrating *decoupled storage & compute* across BI tools.

* **Modular Architecture:** Structured with separation of concerns across `config/` (unified palette and deterministic regional/income color mappings), `utils/` (`@st.cache_data` loader, schema validation, and analytical metrics), and `components/` (top horizontal slicers, KPI cards, and page views).
* **Interactive Capabilities:** Custom cross-filtering across Plotly visuals (`points`, `box`, `lasso` selections with automatic reset on slicer changes), conditional growth styling in the data table, and state-driven contextual drillthrough from **Economy Explorer** to **Economy Profile**.
* **4-Page Analytical Navigation:** Mirrors the Power BI analytical structure across **Global Overview** (Natural World Map, Top 10 ranking, regional/income donuts), **Growth Dynamics & Trends** (toggleable absolute vs. `1960 = 100` index trends, log-scale scatter plot, YoY regional additions, and top growing/contracting economies), **Economy Explorer**, and **Economy Profile** (`1960–2025` historical trajectory and YoY growth bars).

---

## 📁 5. Repository Structure

```text
├── adf/                 # Azure Data Factory pipelines, datasets, and linked services (JSON)
├── assets/              # Architecture diagrams and dashboard screenshots
├── dashboard/
│   ├── powerbi/         # Power BI report (.pbix) and custom theme
│   └── streamlit/       # Modular Streamlit web application (app.py, config/, utils/, components/)
├── databricks/          # PySpark notebooks (.ipynb) for Bronze -> Silver -> Gold transformations
└── README.md
```

---

## 🗺️ 6. Future Improvements (Roadmap)

* **Additional World Bank Indicators:** Expand ingestion to urbanization (`SP.URB.TOTL.IN.ZS`), population density (`EN.POP.DNST`), fertility rate (`SP.DYN.TFRT.IN`), life expectancy (`SP.DYN.LE00.IN`), age dependency ratio (`SP.POP.DPND`), age structure (`0–14`, `15–64`, `65+`), and gender composition.
* **Historical Income Classification:** Incorporate the World Bank historical income classification dataset to enable point-in-time socioeconomic analysis.

---

## 📚 Data Source & Attribution

* **Population Data:** World Development Indicators (`SP.POP.TOTL`), retrieved via World Bank API v2.
* **Economy Metadata:** World Bank Country API (retrieved November 2026).
* *Independent portfolio project. Not affiliated with or endorsed by the World Bank.*