# HR Analytics DataOps — Employee Attrition

An assignment-scale analytics application that turns the IBM HR Employee Attrition CSV into cleaned and normalized datasets, exploratory-analysis reports, and a live Streamlit dashboard. It also demonstrates workflow orchestration with Prefect and read-only consumption of Prefect Cloud's REST API for flow, deployment, flow-run, and task-run metadata.

> **Architecture scope:** this repository contains a locally run Python application integrated with Prefect Cloud's control-plane API. It does not include a deployed cloud web tier, container image, infrastructure-as-code, managed database, or object-storage configuration. The architecture below documents the implementation as it exists, distinguishing local data processing from cloud workflow metadata rather than claiming that this is already deployed as a production cloud service.

## Assignment objectives

The notebook and application cover an end-to-end HR analytics workflow:

1. **Business understanding:** explore employee attrition as an HR/business problem.
2. **Data ingestion:** load the supplied IBM HR analytics employee dataset.
3. **Pre-processing:** profile dimensions, summary statistics, data types, and missing values; impute numeric values with the median and categorical values with the mode; validate the result; report duplicates and non-informative identifier/constant columns; create a separately Min-Max-normalized dataset.
4. **Exploratory data analysis:** calculate numeric correlations and categorical associations (Cramér's V); create age, income, and experience bands; encode categorical fields; calculate Random Forest feature importance; and generate distribution and relationship visualizations.
5. **DataOps and observability:** run the pipeline once or periodically, assign executions a run ID, record structured events and logs, and surface artifacts and execution history in a dashboard.
6. **API integration:** retrieve Prefect flow, deployment, completed flow-run, and task-run metadata through Prefect Cloud's REST API.

`employee_attrition.ipynb` provides the interactive assignment exploration. `pipeline.py`, `prefect_flow.py`, `dashboard.py`, and `api_client.py` implement the repeatable pipeline, orchestration, dashboard, and API integration.

## Architecture

```mermaid
flowchart LR
    subgraph Users[User and application access]
        Analyst[Analyst / evaluator]
        UI[Streamlit dashboard<br/>dashboard.py<br/>10-second UI refresh]
        APIClient[Prefect API client<br/>api_client.py<br/>HTTP POST · 30-second timeout<br/>60-second UI response cache]
    end

    subgraph Runtime[Local Python runtime · application data plane]
        APScheduler[Option A · APScheduler<br/>pipeline.py · every 120 seconds]
        PrefectServe[Option B · Prefect served flow<br/>prefect_flow.py · every 120 seconds]
        Orchestration[HR Analytics Pipeline<br/>run identity · lifecycle · failures]
        Ingestion[Ingestion<br/>read source CSV]
        Preprocessing[Pre-processing<br/>profile · impute · validate<br/>normalize · persist]
        Analysis[EDA<br/>associations · bins · encoding<br/>feature importance · charts]
        LocalStore[(Local filesystem<br/>output CSVs · reports · charts<br/>JSONL activity · application logs)]
    end

    subgraph PrefectCloud[Prefect Cloud · workflow control plane]
        REST[Prefect Cloud REST API<br/>flows/filter · deployments/filter<br/>flow_runs/filter · task_runs/filter]
        Metadata[(Flow · deployment · run<br/>and task metadata)]
    end

    Source[(Versioned source dataset<br/>WA_Fn-UseC_-HR-Employee-Attrition.csv)]

    Analyst -->|browser| UI
    UI -->|read local artifacts| LocalStore
    UI --> APIClient
    APIClient -->|HTTPS · bearer token<br/>Prefect profile credentials| REST
    REST --> Metadata
    REST -->|JSON responses| APIClient

    APScheduler --> Orchestration
    PrefectServe -->|scheduled flow runs| Orchestration
    Orchestration --> Ingestion
    Source --> Ingestion
    Ingestion --> Preprocessing
    Preprocessing -->|cleaned and normalized CSVs<br/>preprocessing reports| LocalStore
    Preprocessing --> Analysis
    Analysis -->|derived CSVs · EDA reports<br/>visualizations · feature importance| LocalStore
    Orchestration -->|structured events and logs| LocalStore
   chestration -. orchestration metadata (when run through Prefect) .-> REST

    classDef local fill:#eaf2ff,stroke:#3769a5,color:#14263d;
    classDef cloud fill:#f0eaff,stroke:#7652a3,color:#24163b;
    classDef data fill:#e9f7ef,stroke:#32805a,color:#153321;
    class UI,APIClient,APScheduler,PrefectServe,Orchestration,Ingestion,Preprocessing,Analysis local;
    class REST,Metadata cloud;
    class LocalStore,Source data;
```
## System Architecture

![Enterprise HR Analytics Architecture](./TierArchitecture.png)

### Architecture and runtime semantics

- **Data plane:** `pipeline.py` runs in the Python environment that can access the input CSV and `output/`. Its stages run sequentially: ingest → preprocess → EDA. Processed data, reports, visualizations, and application logs are filesystem artifacts read by the dashboard.
- **Workflow control plane:** `prefect_flow.py` wraps ingestion, preprocessing, and EDA in Prefect flow/task objects. When connected to Prefect Cloud, Prefect records orchestration metadata there. The flow still reads the repository's local CSV and writes to local disk; Prefect Cloud does not automatically host those files.
- **Dashboard/API:** `dashboard.py` reads local artifacts for analytics views. Its API tab calls `api_client.py` to query Prefect Cloud metadata. A 10-second page refresh does not mean the pipeline runs every 10 seconds; the configured recurring pipeline interval is 120 seconds.
- **Scheduling choice:** the project contains two independent scheduling entry points: APScheduler in `pipeline.py` and Prefect's served deployment in `prefect_flow.py`. Use only one for a given environment unless duplicate runs are intended. Dashboard and worker need access to the same output directory.
- **Run identity and failure behavior:** each execution gets a timestamp-plus-random run ID. Structured events append to `output/logs/activity.jsonl`; standard application logging goes to `output/logs/pipeline.log`. Exceptions are logged and re-raised so the orchestrator can record failure.

## Repository map

| Path | Purpose |
|---|---|
| `Assignment 1.pdf` | Assignment brief. |
| `employee_attrition.ipynb` | Interactive assignment notebook for business context, ingestion, pre-processing, and EDA. |
| `WA_Fn-UseC_-HR-Employee-Attrition.csv` | Input HR attrition dataset. |
| `pipeline.py` | Data pipeline, transformations, reports, chart generation, structured logging, CLI, APScheduler option, and imputation check. |
| `prefect_flow.py` | Prefect flow/tasks and the served 120-second deployment entry point. |
| `api_client.py` | Prefect Cloud API client for flow, deployment, flow-run, and task-run records. |
| `dashboard.py` | Streamlit UI for datasets, reports, EDA charts, pipeline history, and Prefect API results. |
| `requirements.txt` | Python dependency list. |
| `output/` | Processed CSV artifacts; pipeline creates/updates reports, charts, and logs here at runtime. |
| `113.pdf` | Additional PDF present in the repository; not referenced by application code. |

## Requirements

- Python version compatible with the dependencies in `requirements.txt` (including Streamlit and Prefect 3).
- A terminal in the repository root.
- Prefect Cloud credentials/profile only when using the Prefect integration or the dashboard's **API Access** tab. Local pipeline execution and local artifact views do not require Prefect Cloud.

## Quick start

### 1. Create a virtual environment and install dependencies

```bash
python -m venv .venv
```

Activate it, then install dependencies:

```bash
# macOS / Linux
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Run the pipeline once

```bash
python pipeline.py --once
```

This reads `WA_Fn-UseC_-HR-Employee-Attrition.csv` and writes processed datasets, reports, charts, and logs beneath `output/`.

To use the standalone local scheduler instead (one execution every 120 seconds):

```bash
python pipeline.py
```

Stop it with `Ctrl+C`. Do not run this at the same time as the Prefect-served schedule unless duplicate processing is intentional.

### 3. Start the dashboard

In another terminal, with the same environment active and pipeline output available:

```bash
streamlit run dashboard.py
```

Open the local URL printed by Streamlit. The dashboard refreshes every 10 seconds and reads from the repository's `output/` directory. Prefect API data requires a valid Prefect Cloud profile with API URL and key configured.

### 4. Run the Prefect flow (optional)

Configure and authenticate a Prefect profile for your Prefect Cloud workspace using Prefect's supported CLI workflow, then run:

```bash
python prefect_flow.py
```

This serves `hr-analytics-deployment` on a 120-second interval. Keep the process running where the dataset and `output/` filesystem are available. Prefect Cloud stores orchestration metadata; it does not upload the repository's CSVs or output files. The dashboard API tab also needs the Streamlit process to have `PREFECT_API_URL` and `PREFECT_API_KEY` available through its active Prefect settings/profile.

### 5. Run the imputation check

```bash
python pipeline.py --test-imputation
```

The check injects missing values into an in-memory copy, verifies numeric median and categorical mode imputation, and uses temporary output so production artifacts are not changed.

## Generated outputs

A normal pipeline run creates or updates artifacts such as:

```text
output/
├── HR_Analytics_Cleaned.csv
├── HR_Analytics_Normalized.csv
├── HR_Analytics_Binned.csv
├── HR_Analytics_With_Bins.csv
├── HR_Analytics_Encoded.csv
├── charts/
│   └── *.png
├── reports/
│   ├── preprocessing_summary.json
│   ├── summary_statistics.csv
│   ├── data_types.csv
│   ├── missing_values.csv
│   ├── excluded_features.csv
│   ├── normalization_report.csv
│   ├── numeric_correlations.csv
│   ├── strong_numeric_correlations.csv
│   ├── attrition_correlations.csv
│   ├── categorical_associations.csv
│   ├── binning_summary.csv
│   ├── feature_importance.csv
│   └── *_attrition_rates.csv
└── logs/
    ├── activity.jsonl
    └── pipeline.log
```

Generated report and chart directories may not be checked into source control, and checked-in files under `output/` can represent prior executions.

## Prefect API integration

The dashboard makes four POST requests to Prefect Cloud filter endpoints:

1. `POST /flows/filter` — locate **HR Analytics Pipeline**.
2. `POST /deployments/filter` — locate **hr-analytics-deployment** for that flow.
3. `POST /flow_runs/filter` — retrieve the latest completed runs for the flow.
4. `POST /task_runs/filter` — retrieve task runs for the latest completed flow run.

Requests use Prefect settings (`PREFECT_API_URL`, `PREFECT_API_KEY`), require an `https://api.prefect.cloud/` URL, send the key as a bearer token, and have a 30-second timeout. Streamlit caches API results for 60 seconds to avoid four requests on every 10-second UI refresh. The client raises an error if the flow, deployment, or a completed flow run cannot be found.

## Operational boundaries

This is an assignment/demo architecture, not a production deployment claim:

- **Local state:** datasets, reports, event history, and charts are on local disk. A remote or ephemeral worker will not automatically share files with the dashboard; production needs shared durable storage and an artifact retention policy.
- **Scheduling:** APScheduler and Prefect serving are separate schedulers. Use one active schedule per environment and add concurrency/idempotency controls if multiple workers can run.
- **Artifact publication:** outputs are local CSV/report files rather than transactional writes to an object store or database. Concurrent readers can observe artifacts while a run updates them.
- **Credentials:** keep Prefect credentials in the active profile, environment, or a secret manager; never commit API keys, tokens, or workspace secrets. The dashboard can display API request/response data and should only be exposed to trusted users.
- **Scale and reliability:** the code targets small batch data and single-machine execution. Production use would require packaged deployment/runtime, health checks, bounded retries/backoff, concurrency controls, durable shared storage, access control, and monitored alerting.
- **Analytics interpretation:** correlation and Random Forest feature importance are exploratory associations, not causal evidence or validated employee-level predictions. Apply privacy, fairness, and governance controls before using HR analytics to make decisions.

## License

See [`LICENSE`](LICENSE).
