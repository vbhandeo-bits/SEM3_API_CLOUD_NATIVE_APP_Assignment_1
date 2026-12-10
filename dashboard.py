
import streamlit as st
import pandas as pd
import json
from pathlib import Path
from streamlit_autorefresh import st_autorefresh
from api_client import get_application_details

 # PATH CONFIGURATION
 
BASE = Path(__file__).resolve().parent

OUTPUT = BASE / "output"
CHARTS = OUTPUT / "charts"
REPORTS = OUTPUT / "reports"
EVENT_FILE = OUTPUT / "logs" / "activity.jsonl"


 # DASHBOARD CONFIGURATION
 
st.set_page_config(
    page_title="HR DataOps Dashboard",
    page_icon="📊",
    layout="wide"
)

# Refresh dashboard every 10 seconds
st_autorefresh(
    interval=10000,
    key="dashboard_refresh"
)

st.title("HR Analytics - DataOps Dashboard")

st.caption(
    "Automated data ingestion, preprocessing, "
    "exploratory data analysis and pipeline monitoring"
)


 # HELPER FUNCTIONS
 
def read_csv_file(path, **kwargs):

    if not path.exists():
        return None

    try:
        return pd.read_csv(path, **kwargs)

    except (OSError, ValueError, pd.errors.ParserError):
        st.warning(f"Unable to read {path.name}.")
        return None


def read_json_file(path):

    if not path.exists():
        return None

    try:
        with open(path, encoding="utf-8") as file:
            return json.load(file)

    except (OSError, json.JSONDecodeError):
        st.warning(f"Unable to read {path.name}.")
        return None


 # READ PIPELINE EXECUTION HISTORY
 
events = []

if EVENT_FILE.exists():

    with open(EVENT_FILE, encoding="utf-8") as file:

        for line in file:

            try:
                event = json.loads(line)

                if isinstance(event, dict):
                    events.append(event)

            except json.JSONDecodeError:
                pass


history = pd.DataFrame(events)


 # PIPELINE EXECUTION OVERVIEW
 
st.header("Pipeline Execution Overview")

if not history.empty and {"step", "status"}.issubset(history.columns):

    pipeline_runs = history[
        history["step"] == "Pipeline"
    ]

    completed = pipeline_runs[
        pipeline_runs["status"] == "Success"
    ]

    failed = pipeline_runs[
        pipeline_runs["status"] == "Failed"
    ]

    latest = (
        pipeline_runs.iloc[-1]
        if not pipeline_runs.empty
        else {}
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Successful Runs",
        len(completed)
    )

    col2.metric(
        "Failed Runs",
        len(failed)
    )

    col3.metric(
        "Last Run Status",
        latest.get("status", "Not available")
    )

    col4.metric(
        "Configured Schedule",
        "2 Minutes"
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Last Recorded Activity",
        str(latest.get("timestamp", "Not available"))
    )

    duration = latest.get("duration_seconds")

    col2.metric(
        "Last Execution Duration",
        f"{duration} seconds"
        if pd.notna(duration)
        else "Not available"
    )

else:

    st.info(
        "Waiting for the first pipeline execution."
    )


st.divider()


 # DASHBOARD NAVIGATION
 
(
    overview_tab,
    preprocessing_tab,
    eda_tab,
    importance_tab,
    logs_tab,
    api_tab
) = st.tabs([

    "HR Dataset Overview",
    "1.3 Data Pre-processing",
    "1.4 Exploratory Data Analysis",
    "Feature Importance",
    "1.5 Pipeline Activity Logs",
    "2. API Access"

])


 # TAB 1: HR DATASET OVERVIEW
 
with overview_tab:

    st.header("Processed HR Dataset")

    processed_file = (
        OUTPUT / "HR_Analytics_Cleaned.csv"
    )

    data = read_csv_file(processed_file)

    if data is not None:

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Total Employees",
            len(data)
        )

        col2.metric(
            "Total Columns",
            len(data.columns)
        )

        if "Attrition" in data.columns:

            attrition_count = int(
                (data["Attrition"] == "Yes").sum()
            )

            attrition_rate = (
                attrition_count / len(data) * 100
                if len(data) > 0 else 0
            )

            col3.metric(
                "Employees Left",
                attrition_count
            )

            col4.metric(
                "Attrition Rate",
                f"{attrition_rate:.2f}%"
            )

        st.subheader("Cleaned Dataset Preview")

        st.dataframe(
            data.head(20),
            use_container_width=True
        )

        st.download_button(
            label="Download Cleaned Dataset",
            data=data.to_csv(index=False),
            file_name="HR_Analytics_Cleaned.csv",
            mime="text/csv",
            key="overview_download"
        )

        if "Attrition" in data.columns:

            st.subheader("Employee Attrition Distribution")

            attrition_distribution = (
                data["Attrition"].value_counts()
            )

            st.bar_chart(attrition_distribution)

    else:

        st.info(
            "Processed dataset will appear after "
            "the first successful pipeline execution."
        )


 # TAB 2: DATA PRE-PROCESSING
 
with preprocessing_tab:

    st.header("1.3 Data Pre-processing")

    st.caption(
        "Summary statistics, missing-value treatment, "
        "data types and numerical feature normalization"
    )


    # --------------------------------------------------------
    # PREPROCESSING SUMMARY
    # --------------------------------------------------------

    summary_json = (
        REPORTS / "preprocessing_summary.json"
    )

    prep_summary = read_json_file(summary_json)

    if prep_summary is not None:

        st.subheader("Pre-processing Overview")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Records Processed",
            prep_summary.get("rows_processed", 0)
        )

        col2.metric(
            "Total Columns",
            prep_summary.get("total_columns", 0)
        )

        col3.metric(
            "Numerical Columns",
            prep_summary.get("numerical_columns", 0)
        )

        col4.metric(
            "Categorical Columns",
            prep_summary.get("categorical_columns", 0)
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "Missing Values Before",
            prep_summary.get("missing_values_before", 0)
        )

        col2.metric(
            "Missing Values After",
            prep_summary.get("missing_values_after", 0)
        )

        col3.metric(
            "Normalized Features",
            prep_summary.get("normalized_features", 0)
        )

        col4.metric(
            "Duplicate Records",
            prep_summary.get("duplicate_records", 0)
        )

        st.caption(
            f"Run ID: "
            f"{prep_summary.get('run_id', 'Not available')}"
        )

        st.caption(
            f"Last execution: "
            f"{prep_summary.get('timestamp', 'Not available')}"
        )

        st.caption(
            f"Execution duration: "
            f"{prep_summary.get('duration_seconds', 0)} seconds"
        )

        if (
            prep_summary.get("status") == "Success"
            and prep_summary.get("missing_values_after") == 0
        ):

            st.success(
                "Pre-processing completed successfully. "
                "No missing values remain in the dataset."
            )

    else:

        st.info(
            "Pre-processing summary will appear after "
            "the updated preprocessing function executes."
        )

    st.divider()


    # --------------------------------------------------------
    # PREPROCESSING SUB-TABS
    # --------------------------------------------------------

    (
        statistics_tab,
        types_tab,
        missing_tab,
        normalization_tab,
        excluded_tab,
        datasets_tab
    ) = st.tabs([

        "Summary Statistics",
        "Data Types",
        "Missing Values",
        "Normalization",
        "Excluded Features",
        "Processed Datasets"

    ])


    # --------------------------------------------------------
    # SUMMARY STATISTICS
    # --------------------------------------------------------

    with statistics_tab:

        st.subheader("Dataset Summary Statistics")

        summary_file = (
            REPORTS / "summary_statistics.csv"
        )

        summary = read_csv_file(
            summary_file,
            index_col=0
        )

        if summary is not None:

            st.dataframe(
                summary,
                use_container_width=True
            )

            st.download_button(
                label="Download Summary Statistics",
                data=summary.to_csv(),
                file_name="summary_statistics.csv",
                mime="text/csv"
            )

        else:

            st.info(
                "Summary statistics not available."
            )


    # --------------------------------------------------------
    # DATA TYPES
    # --------------------------------------------------------

    with types_tab:

        st.subheader("Column Data Types")

        types_file = REPORTS / "data_types.csv"

        data_types = read_csv_file(types_file)

        if data_types is not None:

            st.dataframe(
                data_types,
                use_container_width=True
            )

            if "Data_Type" in data_types.columns:

                st.subheader("Data Type Distribution")

                type_counts = (
                    data_types["Data_Type"].value_counts()
                )

                st.bar_chart(type_counts)

        else:

            st.info(
                "Data type report not available."
            )


    # --------------------------------------------------------
    # MISSING VALUES AND IMPUTATION
    # --------------------------------------------------------

    with missing_tab:

        st.subheader("Missing Value Analysis")

        st.markdown(
            """
            - Numerical missing values: **Median imputation**
            - Categorical missing values: **Mode imputation**
            """
        )

        missing_file = (
            REPORTS / "missing_values.csv"
        )

        missing = read_csv_file(missing_file)

        if missing is not None:

            required_columns = {

                "Column",
                "Missing_Before",
                "Missing_After",
                "Values_Imputed"

            }

            if required_columns.issubset(missing.columns):

                total_before = int(
                    missing["Missing_Before"].sum()
                )

                total_after = int(
                    missing["Missing_After"].sum()
                )

                total_imputed = int(
                    missing["Values_Imputed"].sum()
                )

                col1, col2, col3 = st.columns(3)

                col1.metric(
                    "Before Imputation",
                    total_before
                )

                col2.metric(
                    "After Imputation",
                    total_after
                )

                col3.metric(
                    "Values Imputed",
                    total_imputed
                )

                st.dataframe(
                    missing,
                    use_container_width=True
                )

                affected_columns = missing[
                    missing["Missing_Before"] > 0
                ]

                if not affected_columns.empty:

                    st.subheader(
                        "Missing Values Before vs After"
                    )

                    st.bar_chart(
                        affected_columns.set_index("Column")[
                            [
                                "Missing_Before",
                                "Missing_After"
                            ]
                        ]
                    )

                else:

                    st.success(
                        "No missing values were detected. "
                        "Imputation was not required "
                        "for this dataset."
                    )

                if total_after > 0:

                    st.error(
                        "Missing values remain after "
                        "pre-processing."
                    )

            else:

                # Compatibility with older pipeline reports
                st.dataframe(
                    missing,
                    use_container_width=True
                )

                st.warning(
                    "An older missing-value report was found. "
                    "Run the updated preprocessing function "
                    "to generate before-and-after statistics."
                )

        else:

            st.info(
                "Missing-value report not available."
            )


    # --------------------------------------------------------
    # NORMALIZATION
    # --------------------------------------------------------

    with normalization_tab:

        st.subheader("Numerical Feature Normalization")

        st.markdown(
            """
            Numerical features are normalized to the range
            **[0, 1]** using the **MinMaxScaler**.

            Employee identifiers and constant features
            are excluded from normalization.
            """
        )

        st.latex(
            r"x_{\mathrm{normalized}}"
            r"=\frac{x-x_{\min}}{x_{\max}-x_{\min}}"
        )

        normalization_file = (
            REPORTS / "normalization_report.csv"
        )

        normalization = read_csv_file(
            normalization_file
        )

        if normalization is not None:

            st.subheader("Normalization Report")

            st.dataframe(
                normalization,
                use_container_width=True
            )

            st.download_button(
                label="Download Normalization Report",
                data=normalization.to_csv(index=False),
                file_name="normalization_report.csv",
                mime="text/csv"
            )

        else:

            st.info(
                "Normalization report not available."
            )

        normalized_file = (
            OUTPUT / "HR_Analytics_Normalized.csv"
        )

        normalized = read_csv_file(normalized_file)

        if normalized is not None:

            st.subheader("Normalized Dataset Preview")

            st.dataframe(
                normalized.head(20),
                use_container_width=True
            )

            st.download_button(
                label="Download Normalized Dataset",
                data=normalized.to_csv(index=False),
                file_name="HR_Analytics_Normalized.csv",
                mime="text/csv",
                key="normalization_download"
            )

        else:

            st.info(
                "Normalized dataset not available."
            )


    # --------------------------------------------------------
    # EXCLUDED FEATURES
    # --------------------------------------------------------

    with excluded_tab:

        st.subheader("Non-Informative Features")

        excluded_file = (
            REPORTS / "excluded_features.csv"
        )

        excluded = read_csv_file(excluded_file)

        if excluded is not None:

            st.metric(
                "Features Excluded",
                len(excluded)
            )

            st.dataframe(
                excluded,
                use_container_width=True
            )

            st.caption(
                "Employee identifiers and constant features "
                "are excluded from normalization but "
                "retained in the cleaned dataset."
            )

        else:

            st.info(
                "Excluded features report not available."
            )


    # --------------------------------------------------------
    # PROCESSED DATASETS
    # --------------------------------------------------------

    with datasets_tab:

        st.subheader("Processed Datasets")

        dataset_option = st.radio(

            "Select Dataset",

            [
                "Cleaned Dataset",
                "Normalized Dataset"
            ],

            horizontal=True

        )

        dataset_files = {

            "Cleaned Dataset":
                "HR_Analytics_Cleaned.csv",

            "Normalized Dataset":
                "HR_Analytics_Normalized.csv"

        }

        selected_file = (
            OUTPUT / dataset_files[dataset_option]
        )

        selected_data = read_csv_file(selected_file)

        if selected_data is not None:

            col1, col2 = st.columns(2)

            col1.metric(
                "Total Records",
                len(selected_data)
            )

            col2.metric(
                "Total Columns",
                len(selected_data.columns)
            )

            st.dataframe(
                selected_data,
                use_container_width=True
            )

            st.download_button(
                label=f"Download {dataset_option}",
                data=selected_data.to_csv(index=False),
                file_name=dataset_files[dataset_option],
                mime="text/csv",
                key="processed_dataset_download"
            )

        else:

            st.info(
                f"{dataset_option} is not available."
            )


 # TAB 3: EXPLORATORY DATA ANALYSIS
 
with eda_tab:

    st.header("1.4 Exploratory Data Analysis")

    st.caption(
        "Univariate analysis, bivariate analysis, "
        "correlations and feature relationships"
    )

    chart_files = sorted(
        CHARTS.glob("*.png")
    )

    if chart_files:

        st.metric(
            "Generated EDA Visualizations",
            len(chart_files)
        )

        for i in range(0, len(chart_files), 2):

            cols = st.columns(2)

            for col, chart in zip(

                cols,
                chart_files[i:i + 2]

            ):

                with col:

                    st.image(
                        str(chart),
                        caption=chart.stem.replace(
                            "_", " "
                        ).title(),
                        use_container_width=True
                    )

    else:

        st.info(
            "Charts will appear after EDA runs."
        )


 # TAB 4: FEATURE IMPORTANCE
 
with importance_tab:

    st.header("Feature Importance")

    st.caption(
        "Identification of features associated "
        "with employee attrition"
    )

    importance_file = (
        REPORTS / "feature_importance.csv"
    )

    importance = read_csv_file(importance_file)

    if importance is not None:

        st.subheader("Top 15 Important Features")

        st.dataframe(
            importance.head(15),
            use_container_width=True
        )

        st.download_button(
            label="Download Feature Importance Report",
            data=importance.to_csv(index=False),
            file_name="feature_importance.csv",
            mime="text/csv"
        )

    else:

        st.info(
            "Feature importance will appear "
            "after EDA runs."
        )


 # TAB 5: PIPELINE ACTIVITY LOGS
 
with logs_tab:

    st.header("1.5 DataOps - Pipeline Activity Logs")

    st.caption(
        "Monitoring automated pipeline executions "
        "configured to run every two minutes"
    )

    if not history.empty:

        st.subheader("Pipeline Execution History")

        filtered_history = history.copy()

        col1, col2, col3 = st.columns(3)


        # Filter by pipeline run ID
        with col1:

            if "run_id" in history.columns:

                run_ids = sorted(
                    history["run_id"]
                    .dropna()
                    .astype(str)
                    .unique()
                    .tolist()
                )

                selected_run = st.selectbox(

                    "Filter by Run ID",

                    ["All"] + run_ids

                )

                if selected_run != "All":

                    filtered_history = filtered_history[
                        filtered_history["run_id"]
                        .astype(str) == selected_run
                    ]


        # Filter by activity
        with col2:

            if "step" in history.columns:

                steps = sorted(
                    history["step"]
                    .dropna()
                    .astype(str)
                    .unique()
                    .tolist()
                )

                selected_step = st.selectbox(

                    "Filter by Activity",

                    ["All"] + steps

                )

                if selected_step != "All":

                    filtered_history = filtered_history[
                        filtered_history["step"]
                        == selected_step
                    ]


        # Filter by execution status
        with col3:

            if "status" in history.columns:

                statuses = sorted(
                    history["status"]
                    .dropna()
                    .astype(str)
                    .unique()
                    .tolist()
                )

                selected_status = st.selectbox(

                    "Filter by Status",

                    ["All"] + statuses

                )

                if selected_status != "All":

                    filtered_history = filtered_history[
                        filtered_history["status"]
                        == selected_status
                    ]


        st.metric(
            "Activity Records",
            len(filtered_history)
        )

        # Display newest records first
        st.dataframe(
            filtered_history.iloc[::-1],
            use_container_width=True
        )

        st.download_button(
            label="Download Pipeline Activity Logs",
            data=filtered_history.to_csv(index=False),
            file_name="pipeline_activity_logs.csv",
            mime="text/csv"
        )

        if "status" in history.columns:

            st.subheader("Activity Status Distribution")

            st.bar_chart(
                history["status"].value_counts()
            )

    else:

        st.info(
            "Waiting for pipeline activity logs."
        )


    # --------------------------------------------------------
    # RAW PIPELINE LOGS
    # --------------------------------------------------------

    st.subheader("Raw Pipeline Logs")

    raw_log_file = (
        OUTPUT / "logs" / "pipeline.log"
    )

    if raw_log_file.exists():

        with st.expander("View Raw Pipeline Logs"):

            try:

                with open(
                    raw_log_file,
                    encoding="utf-8",
                    errors="replace"
                ) as file:

                    log_lines = file.readlines()

                st.code(
                    "".join(log_lines[-200:]),
                    language="text"
                )

            except OSError:

                st.warning(
                    "Unable to read pipeline log file."
                )

    else:

        st.info(
            "Raw pipeline logs are not available."
        )


 # TAB 6: SUB-OBJECTIVE 2 - API ACCESS
 
with api_tab:

    st.header("Sub-Objective 2: API Access")

    st.caption(
        "Retrieving HR Analytics application details "
        "through Prefect Cloud's built-in REST APIs"
    )

    # Cache API responses to avoid unnecessary requests
    # during the dashboard's 10-second refresh cycle.
    @st.cache_data(ttl=60, show_spinner=False)
    def fetch_api_details():
        return get_application_details()

    if st.button("Refresh API Data"):
        fetch_api_details.clear()

    try:

        with st.spinner("Retrieving Prefect Cloud API data..."):
            api_results = fetch_api_details()

        # ----------------------------------------------------
        # API EXECUTION SUMMARY
        # ----------------------------------------------------

        successful_requests = sum(
            result["status_code"] == 200
            for result in api_results.values()
        )

        records_retrieved = sum(
            len(result["data"])
            for result in api_results.values()
        )

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "API Endpoints",
            len(api_results)
        )

        col2.metric(
            "Successful Requests",
            successful_requests
        )

        col3.metric(
            "Records Retrieved",
            records_retrieved
        )

        col4.metric(
            "API Connection",
            "Connected"
        )

        if successful_requests == len(api_results):
            st.success(
                "All four Prefect Cloud API requests "
                "completed successfully."
            )

        # ----------------------------------------------------
        # API STATUS SUMMARY
        # ----------------------------------------------------

        st.subheader("API Request Status")

        api_summary = pd.DataFrame([
            {
                "Application Detail": name,
                "HTTP Method": result["method"],
                "Endpoint": "/" + result["endpoint"],
                "HTTP Status": result["status_code"],
                "Records Retrieved": len(result["data"])
            }
            for name, result in api_results.items()
        ])

        st.dataframe(
            api_summary,
            use_container_width=True,
            hide_index=True
        )

        st.divider()

        # ----------------------------------------------------
        # INDIVIDUAL API TABS
        # ----------------------------------------------------

        (
            flow_api_tab,
            deployment_api_tab,
            flow_run_api_tab,
            task_run_api_tab
        ) = st.tabs([

            "Flow Details",
            "Deployment Details",
            "Flow Run Details",
            "Task Run Details"

        ])

        # ----------------------------------------------------
        # API 1: FLOW DETAILS
        # ----------------------------------------------------

        with flow_api_tab:

            st.subheader("API 1 - Flow Details")

            result = api_results["Flow Details"]

            st.code(
                "POST /flows/filter",
                language="text"
            )

            st.metric(
                "HTTP Status",
                result["status_code"]
            )

            flows = pd.DataFrame(result["data"])

            columns = [
                "id",
                "name",
                "created",
                "updated",
                "tags"
            ]

            available = [
                col for col in columns
                if col in flows.columns
            ]

            st.dataframe(
                flows[available],
                use_container_width=True,
                hide_index=True
            )

            with st.expander("JSON Request Body"):
                st.json(result["request_body"])

            with st.expander("JSON API Response"):
                st.json(result["data"])

        # ----------------------------------------------------
        # API 2: DEPLOYMENT DETAILS
        # ----------------------------------------------------

        with deployment_api_tab:

            st.subheader("API 2 - Deployment Details")

            result = api_results["Deployment Details"]

            st.code(
                "POST /deployments/filter",
                language="text"
            )

            st.metric(
                "HTTP Status",
                result["status_code"]
            )

            deployments = pd.DataFrame(result["data"])

            columns = [
                "id",
                "name",
                "flow_id",
                "created",
                "updated",
                "paused",
                "status"
            ]

            available = [
                col for col in columns
                if col in deployments.columns
            ]

            st.dataframe(
                deployments[available],
                use_container_width=True,
                hide_index=True
            )

            st.subheader("Deployment Scheduling Configuration")

            for deployment in result["data"]:

                st.write(
                    "Deployment:",
                    deployment.get("name")
                )

                schedules = deployment.get("schedules")

                if schedules:
                    st.json(schedules)
                elif deployment.get("schedule"):
                    st.json(deployment["schedule"])
                else:
                    st.info("No schedule returned by the API.")

            with st.expander("JSON Request Body"):
                st.json(result["request_body"])

            with st.expander("JSON API Response"):
                st.json(result["data"])

        # ----------------------------------------------------
        # API 3: FLOW RUN DETAILS
        # ----------------------------------------------------

        with flow_run_api_tab:

            st.subheader("API 3 - Flow Run Details")

            result = api_results["Flow Run Details"]

            st.code(
                "POST /flow_runs/filter",
                language="text"
            )

            st.metric(
                "HTTP Status",
                result["status_code"]
            )

            runs = pd.DataFrame(result["data"])

            st.metric(
                "Completed Flow Runs Retrieved",
                len(runs)
            )

            columns = [
                "id",
                "name",
                "state_name",
                "state_type",
                "expected_start_time",
                "start_time",
                "end_time",
                "total_run_time"
            ]

            available = [
                col for col in columns
                if col in runs.columns
            ]

            st.dataframe(
                runs[available],
                use_container_width=True,
                hide_index=True
            )

            if {"start_time", "total_run_time"}.issubset(
                runs.columns
            ):

                st.subheader("Flow Execution Duration")

                chart_data = runs[
                    ["start_time", "total_run_time"]
                ].copy()

                chart_data["start_time"] = pd.to_datetime(
                    chart_data["start_time"],
                    errors="coerce",
                    utc=True
                )

                chart_data = (
                    chart_data
                    .dropna()
                    .sort_values("start_time")
                    .set_index("start_time")
                )

                if not chart_data.empty:
                    st.line_chart(chart_data)

                st.caption(
                    "Execution duration in seconds"
                )

            with st.expander("JSON Request Body"):
                st.json(result["request_body"])

            with st.expander("JSON API Response"):
                st.json(result["data"])

        # ----------------------------------------------------
        # API 4: TASK RUN DETAILS
        # ----------------------------------------------------

        with task_run_api_tab:

            st.subheader("API 4 - Task Run Details")

            result = api_results["Task Run Details"]

            st.code(
                "POST /task_runs/filter",
                language="text"
            )

            st.metric(
                "HTTP Status",
                result["status_code"]
            )

            tasks = pd.DataFrame(result["data"])

            st.metric(
                "Tasks Retrieved",
                len(tasks)
            )

            columns = [
                "id",
                "name",
                "flow_run_id",
                "state_name",
                "state_type",
                "start_time",
                "end_time",
                "total_run_time"
            ]

            available = [
                col for col in columns
                if col in tasks.columns
            ]

            st.dataframe(
                tasks[available],
                use_container_width=True,
                hide_index=True
            )

            if {"name", "total_run_time"}.issubset(
                tasks.columns
            ):

                st.subheader("Task Execution Duration")

                st.bar_chart(
                    tasks.set_index("name")["total_run_time"]
                )

                st.caption(
                    "Task execution duration in seconds"
                )

            with st.expander("JSON Request Body"):
                st.json(result["request_body"])

            with st.expander("JSON API Response"):
                st.json(result["data"])

        # ----------------------------------------------------
        # DOWNLOAD API RESULTS
        # ----------------------------------------------------

        st.divider()

        st.download_button(
            label="Download Complete API Results",
            data=json.dumps(
                api_results,
                indent=4,
                default=str
            ),
            file_name="prefect_api_results.json",
            mime="application/json"
        )

        st.caption(
            "API responses are cached for 60 seconds. "
            "Use Refresh API Data to retrieve fresh results."
        )

    except Exception as error:

        st.error(
            "Unable to retrieve Prefect Cloud API details."
        )

        st.write(str(error))

        st.info(
            "Ensure that the hr-cloud profile is active "
            "and Prefect Cloud authentication is configured."
        )

 # FOOTER
 
st.divider()

st.caption(
    "HR Analytics | Automated DataOps Pipeline | "
    "AIMLCZG549 - API-driven Cloud Native Solutions"
)

st.caption(
    "Dashboard refresh interval: 10 seconds | "
    "Configured pipeline scheduling interval: 2 minutes"
)
