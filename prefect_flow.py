
import time
import pandas as pd

from datetime import datetime
from uuid import uuid4

from prefect import flow, task, get_run_logger
from prefect.cache_policies import NO_CACHE

import pipeline


 # TASK 1: DATA INGESTION
 
@task(
    name="Data Ingestion",
    log_prints=True,
    cache_policy=NO_CACHE
)
def ingest_data(run_id):

    logger = get_run_logger()

    logger.info("Loading the HR Employee Attrition dataset")

    data = pd.read_csv(pipeline.DATASET)

    pipeline.log_event({
        "run_id": run_id,
        "step": "Dataset loading",
        "status": "Success",
        "rows": len(data),
        "columns": len(data.columns)
    })

    logger.info(
        f"Loaded {len(data)} records and "
        f"{len(data.columns)} columns"
    )

    return data


 # TASK 2: DATA PRE-PROCESSING
 
@task(
    name="Data Pre-processing",
    log_prints=True,
    cache_policy=NO_CACHE
)
def preprocessing_task(data, run_id):

    logger = get_run_logger()

    logger.info("Starting data preprocessing")

    cleaned_data = pipeline.preprocess(
        data,
        run_id=run_id
    )

    logger.info("Data preprocessing completed")

    return cleaned_data


 # TASK 3: EXPLORATORY DATA ANALYSIS
 
@task(
    name="Exploratory Data Analysis",
    log_prints=True,
    cache_policy=NO_CACHE
)
def eda_task(data, run_id):

    logger = get_run_logger()

    logger.info("Starting exploratory data analysis")

    pipeline.perform_eda(
        data,
        run_id=run_id
    )

    logger.info("Exploratory data analysis completed")


 # MAIN PREFECT FLOW
 
@flow(
    name="HR Analytics Pipeline",
    log_prints=True
)
def hr_analytics_flow():

    pipeline.configure(pipeline.OUTPUT)

    logger = get_run_logger()

    start = time.monotonic()

    run_id = (
        datetime.now().strftime("%Y%m%d_%H%M%S")
        + "_"
        + uuid4().hex[:8]
    )

    pipeline.log_event({
        "run_id": run_id,
        "step": "Pipeline",
        "status": "Started"
    })

    logger.info(f"Pipeline started. Run ID: {run_id}")

    try:

        # Task 1: Data ingestion
        data = ingest_data(run_id)

        # Task 2: Data preprocessing
        cleaned_data = preprocessing_task(
            data,
            run_id
        )

        # Task 3: Exploratory data analysis
        eda_task(
            cleaned_data,
            run_id
        )

        duration = round(
            time.monotonic() - start,
            2
        )

        pipeline.log_event({
            "run_id": run_id,
            "step": "Pipeline",
            "status": "Success",
            "rows_processed": len(cleaned_data),
            "duration_seconds": duration
        })

        logger.info(
            f"Pipeline completed successfully "
            f"in {duration} seconds"
        )

    except Exception as error:

        pipeline.log_event({
            "run_id": run_id,
            "step": "Pipeline",
            "status": "Failed",
            "error": str(error),
            "duration_seconds": round(
                time.monotonic() - start,
                2
            )
        })

        logger.exception("Pipeline execution failed")

        raise


 # SINGLE EXECUTION FOR LOCAL TESTING
 
if __name__ == "__main__":

    hr_analytics_flow.serve(
        name="hr-analytics-deployment",
        interval=120
    )