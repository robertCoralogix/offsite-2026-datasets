import os
import requests
import json
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv

load_dotenv()

today_start = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
today_end = today_start + timedelta(days=1)

REGION_HOSTS = {
    "EU1": "api.coralogix.com",
    "EU2": "api.eu2.coralogix.com",
    "US1": "api.coralogix.us",
    "US2": "api.cx498.coralogix.com",
    "AP1": "api.coralogix.in",
    "AP2": "api.coralogixsg.com",
    "AP3": "api.ap3.coralogix.com",
}

RESULTS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results.json")

region = os.environ.get("CX_REGION_BACKGROUND_QUERIES", "EU2")
endpoint = f"https://{REGION_HOSTS[region]}/api/v1/dataprime/background-query"
api_key = os.environ["CX_BACKGROUND_QUERIES_KEY"]
headers = {
    "Content-Type": "application/json",
    "Authorization": f"Bearer {api_key}"
}
payload = {
    "query": """ 
source spans 
| filter $m.duration != null && $d.tags['http.route'] != null 
| groupby 
    $m.timestamp/1d as day,
    $d.tags['http.route'] as endpoint, 
    $d.tags['http.method'] as method 
  aggregate 
    count() as requests, 
    avg($m.duration) as avg_duration, 
    percentile(0.95, $m.duration) as p95_duration 
""",
    "syntax": "QUERY_SYNTAX_DATAPRIME",
    "startDate": today_start.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "endDate": today_end.strftime("%Y-%m-%dT%H:%M:%SZ"),
    "name": "first_append",
    "resultsDestination": {
        "persistentDestination": {
            "datasets": [
                {
                    "dataspace": "default",
                    "dataset": "datasets_2026_version_trial",
                    # "writeMode": "DATASET_WRITE_MODE_APPEND"
                    "writeMode":"DATASET_WRITE_MODE_OVERWRITE"
                }
            ],
            "partitioning": {
                "dateHourPartitioned": {
                    "dataprimePath": "$d.day"
                }
            }
        }
    }
}
response = requests.post(endpoint, headers=headers, json=payload)

results = []
if response.status_code == 200:
    try:
        for part in response.text.strip().split("\n"):
            entry = json.loads(part)
            print(entry)
            results.append(entry)
    except json.JSONDecodeError:
        print("Response is not valid JSON:")
        print(response.text)
        results.append({"raw_response": response.text})
else:
    print(f"Request failed with status code {response.status_code}")
    print(response.text)
    results.append({
        "status_code": response.status_code,
        "body": response.text,
    })

with open(RESULTS_FILE, "w") as f:
    json.dump(results, f, indent=2)
