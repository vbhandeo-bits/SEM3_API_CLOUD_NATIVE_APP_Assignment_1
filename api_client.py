
import requests
import json

from prefect.settings import (
    PREFECT_API_URL,
    PREFECT_API_KEY
)


# ============================================================
# APPLICATION CONFIGURATION
# ============================================================

FLOW_NAME = "HR Analytics Pipeline"
DEPLOYMENT_NAME = "hr-analytics-deployment"


# ============================================================
# PREFECT CLOUD API REQUEST
# ============================================================

def api_request(endpoint, payload=None):

    api_url = PREFECT_API_URL.value()
    api_key = PREFECT_API_KEY.value()

    if not api_url or not api_key:

        raise RuntimeError(
            "Prefect Cloud credentials are not configured. "
            "Activate the hr-cloud profile and log in."
        )

    if not api_url.startswith(
        "https://api.prefect.cloud/"
    ):

        raise RuntimeError(
            "The active profile is not connected "
            "to Prefect Cloud."
        )

    url = f"{api_url.rstrip('/')}/{endpoint.lstrip('/')}"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    response = requests.post(
        url,
        headers=headers,
        json=payload or {},
        timeout=30
    )

    response.raise_for_status()

    return {
        "method": "POST",
        "endpoint": endpoint,
        "status_code": response.status_code,
        "request_body": payload or {},
        "data": response.json()
    }


# ============================================================
# API 1: RETRIEVE FLOW DETAILS
# ============================================================

def get_flows():

    return api_request(
        "flows/filter",
        {
            "flows": {
                "name": {
                    "any_": [FLOW_NAME]
                }
            },
            "limit": 10
        }
    )


# ============================================================
# API 2: RETRIEVE DEPLOYMENT DETAILS
# ============================================================

def get_deployments(flow_id):

    return api_request(
        "deployments/filter",
        {
            "flows": {
                "id": {
                    "any_": [flow_id]
                }
            },
            "deployments": {
                "name": {
                    "any_": [DEPLOYMENT_NAME]
                }
            },
            "limit": 10
        }
    )


# ============================================================
# API 3: RETRIEVE FLOW EXECUTION DETAILS
# ============================================================

def get_flow_runs(flow_id):

    return api_request(
        "flow_runs/filter",
        {
            "flows": {
                "id": {
                    "any_": [flow_id]
                }
            },
            "flow_runs": {
                "state": {
                    "type": {
                        "any_": ["COMPLETED"]
                    }
                }
            },
            "sort": "START_TIME_DESC",
            "limit": 20
        }
    )

# ============================================================
# API 4: RETRIEVE TASK EXECUTION DETAILS
# ============================================================

def get_task_runs(flow_run_id):

    return api_request(
        "task_runs/filter",
        {
            "flow_runs": {
                "id": {
                    "any_": [flow_run_id]
                }
            },
            "limit": 100
        }
    )


# ============================================================
# RETRIEVE ALL APPLICATION DETAILS
# ============================================================

def get_application_details():

    # API 1: Flow details
    flows = get_flows()

    if not flows["data"]:

        raise RuntimeError(
            "HR Analytics Pipeline was not found."
        )

    flow_id = flows["data"][0]["id"]

    # API 2: Deployment details
    deployments = get_deployments(flow_id)

    if not deployments["data"]:

        raise RuntimeError(
            "HR Analytics deployment was not found."
        )

    # API 3: Flow execution details
    flow_runs = get_flow_runs(flow_id)

    completed_runs = flow_runs["data"]

    if not completed_runs:

        raise RuntimeError(
            "No completed flow executions were found."
        )

    # Use the latest completed flow run
    latest_run_id = completed_runs[0]["id"]

    # API 4: Task execution details
    task_runs = get_task_runs(latest_run_id)

    return {
        "Flow Details": flows,
        "Deployment Details": deployments,
        "Flow Run Details": flow_runs,
        "Task Run Details": task_runs
    }


# ============================================================
# TERMINAL TEST
# ============================================================

if __name__ == "__main__":

    print("=" * 65)
    print("HR ANALYTICS - PREFECT CLOUD API TEST")
    print("=" * 65)

    try:

        results = get_application_details()

        for name, result in results.items():

            print("\n" + "-" * 65)
            print(name)
            print("-" * 65)

            print("HTTP Method:", result["method"])
            print("Endpoint:", result["endpoint"])
            print("HTTP Status:", result["status_code"])
            print("Records Retrieved:", len(result["data"]))

            print("\nRequest Body:")

            print(
                json.dumps(
                    result["request_body"],
                    indent=4
                )
            )

            print("\nSample Response:")

            print(
                json.dumps(
                    result["data"][:1],
                    indent=4,
                    default=str
                )
            )

        if all(
            result["status_code"] == 200
            and bool(result["data"])
            for result in results.values()
        ):

            print("\n" + "=" * 65)
            print("SUCCESS: All four API requests passed.")
            print("=" * 65)

        else:

            raise RuntimeError(
                "One or more APIs returned no records."
            )

    except Exception as error:

        print("\nAPI TEST FAILED:", error)

        raise SystemExit(1)
