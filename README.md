# offsite-2026-summer-datasets

### Adds to Install beforehand ###

* Homebrew: https://brew.sh/
* Python 3.9+ and pip
```bash
brew install python@3.14
```
* Docker Desktop: https://www.docker.com/products/docker-desktop/


### Manual Steps to do in the Account ### 

1. Go to `Data Flow` > `Dataspace Management` > Create 3 datasets for logs: 
default/datasets_2026_backend
default/datasets_2026_rum
default/datasets_2026_security

2. Go to `Data Flow` > `Dataspace Management` > `System Tab` > And enable write access for all the datasets you see there.

3. You will need to fill in a `.env` file with the needed Coralogix API keys. You have a `model.env` as strating point. 
* CX_POLICIES_API_KEY -> Personal API KEY with Permissions to Create TCO Policies
* CX_REGION -> your team's Coralogix Region


#### Create a Python3 Virtual Env ####

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r create_tco/requirements.txt -r background_queries/requirements.txt -r parquet_columns/requirements.txt
```

#### Run With These ###

* Activate venv (if it is not already active):
```bash
source .venv/bin/activate
```

* Actual run: 
```bash
python create_tco/create_tco_policy.py
```

* To deactivate venv:
```bash
deactivate
```
