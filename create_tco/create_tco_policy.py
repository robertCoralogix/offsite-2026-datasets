import json
import os
import requests
from dotenv import load_dotenv

load_dotenv()

REGION_HOSTS = {
    "EU1": "api.coralogix.com",
    "EU2": "api.eu2.coralogix.com",
    "US1": "api.coralogix.us",
    "US2": "api.cx498.coralogix.com",
    "AP1": "api.coralogix.in",
    "AP2": "api.coralogixsg.com",
    "AP3": "api.ap3.coralogix.com",
}

RESULTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "tco_results.json")


def _append_result(url, headers, payload, resp):
    try:
        response_body = resp.json()
    except ValueError:
        response_body = resp.text

    entry = {
        "request": {
            "method": "POST",
            "url": url,
            "headers": {**headers, "Authorization": "Bearer ***"},
            "body": payload,
        },
        "response": {
            "status_code": resp.status_code,
            "body": response_body,
        },
    }

    try:
        with open(RESULTS_FILE, "r") as f:
            results = json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        results = []
    results.append(entry)
    with open(RESULTS_FILE, "w") as f:
        json.dump(results, f, indent=2)


def create_tco_policy(name, targets, application=None,
                    region=os.environ.get("CX_REGION", "EU2"), 
                    severities=None, 
                    dpxl_expression=None,
                    priority="PRIORITY_TYPE_UNSPECIFIED",
                    description=""):
    if dpxl_expression is not None:
        log_rules = {"dpxlExpression": dpxl_expression or "true"}
    else:
        severities = severities or [
            "SEVERITY_DEBUG", "SEVERITY_VERBOSE", "SEVERITY_INFO",
            "SEVERITY_WARNING", "SEVERITY_ERROR", "SEVERITY_CRITICAL",
        ]
        log_rules = {"severities": severities}

    payload = {
        "name": name,
        "description": description,
        "priority": priority,
        "logRules": log_rules,
        "placement": {
            "first": {},
        },
        "targets": [
            {
                "dataset": dataset,
                "dataspace": dataspace,
                "priority": target_priority
            }
                for dataset, dataspace, target_priority in targets
        ],
    }
    if application:
        payload["applicationRule"] = {
            "ruleTypeId": "RULE_TYPE_ID_IS",
            "name": application,
        }
    url = f"https://{REGION_HOSTS[region]}/mgmt/openapi/5/dataplans/policies/v1"
    headers = {
        "Authorization": f"Bearer {os.environ['CX_POLICIES_API_KEY']}",
        "Content-Type": "application/json",
    }
    resp = requests.post(url, headers=headers, json=payload)
    _append_result(url, headers, payload, resp)
    resp.raise_for_status()
    return resp.json()


if __name__ == "__main__":
    backend_result = create_tco_policy(
        name="datasets_2026_july_python-backend",
        application="python-backend_trex",
        targets=[
            ("logs", "default", "PRIORITY_TYPE_HIGH"),
            ("datasets_2026_backend", "default", "PRIORITY_TYPE_MEDIUM"),
        ],
    )
    print(backend_result)

    security_result = create_tco_policy(
        name="datasets_2026_july_security",
        application="security_trex",
        targets=[
            ("logs", "default", "PRIORITY_TYPE_HIGH"),
            ("datasets_2026_security", "default", "PRIORITY_TYPE_MEDIUM"),
        ],
    )
    print(security_result)

    rum_result = create_tco_policy(
        name="datasets_2026_july_rum",
        dpxl_expression="<v1>$d.cx_rum.labels.zoo_specific_label_123 == 'dinosaur_friendly'",
        targets=[
            ("datasets_2026_rum", "default", "PRIORITY_TYPE_MEDIUM"),
        ],
    )
    print(rum_result)
