# offsite-2026-summer-datasets

### Quick Setup ###

Run `./setup.sh` from the repo root - it installs the prerequisites, creates the venv, installs all the Python deps, and creates your `.env` from `model.env`:
```bash
./setup.sh
```
It can't do the Coralogix/AWS account steps for you (dataset creation, API keys, AWS login), so read through `Manual Preparation Steps` below and finish those - the script tells you exactly which ones are left when it's done.

### Apps to Install beforehand ###

* Homebrew: https://brew.sh/
* Python 3.9+ and pip
```bash
brew install python@3.14
```
* AWS CLI
```bash
brew install awscli
```


### Manual Preparation Steps ### 

1. In you Coralogix Account, Go to `Data Flow` > `Dataspace Management` > Create 4 datasets for logs: 
default/datasets_2026_backend
default/datasets_2026_rum
default/datasets_2026_security
default/datasets_2026_version_trial

2. In you Coralogix Account, Go to `Data Flow` > `Dataspace Management` > `System Tab` > And enable write access for all the datasets you see there.

3. You will need to fill in a `.env` file with the needed Coralogix API keys, here. You have a `model.env` as strating point. 
* CX_POLICIES_API_KEY -> Personal API KEY with Permissions to Create TCO Policies
* CX_REGION -> your team's Coralogix Region
* CX_BACKGROUND_QUERIES_KEY -> Personal API KEY with Permissions to Query Data
* S3_ARCHIVE_BUCKET -> the name of the bucket you have in the account
* S3_ARCHIVE_REGION -> the AWS region for your account

4. Log in to AWS: 
* Be sure to be logged in the AWS account (where your S3 archive resides) in any browser
* in the console run `aws login`.
You have to be authenticated before running the parquet files scripts under `parquet_columns/`, since they read the archive bucket directly via S3.
If you wish to logout, you can use(`aws logout`) or simply wait for the session to be automatically disconnected(a few hours). 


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

#### Create TCO policies ###

Creates the TCO routing policies for the `datasets_2026_backend`, `datasets_2026_security` and `datasets_2026_rum` datasets (results get logged to `create_tco/tco_results.json`):
```bash
python create_tco/create_tco_policy.py
```

#### Scanning wide-parquet-v1 columns (normal) ###

The v1 datasets (`datasets_2026_backend`, `datasets_2026_security`, `datasets_2026_rum`, `rum.events`) already receive live data once the TCO policies above are routing logs into them:
```bash
python parquet_columns/scan_dataset_columns.py
```

#### Scanning wide-parquet-v3 columns ###

`default/datasets_2026_version_trial` needs to be populated before it can be scanned, so run these in order:

1. Run `background_queries/submit_background_query_to_dataset.py` to submit the background query that writes into `default/datasets_2026_version_trial`.
```bash
python background_queries/submit_background_query_to_dataset.py
```
2. Wait for the background query to finish writing the dataset (check `background_queries/results.json` / the platform UI).
3. Only then uncomment the `DATASPACE_PREFIX_V3` / `DATASETS_V3` block at the bottom of `parquet_columns/scan_dataset_columns.py` and run the scan:
```bash
python parquet_columns/scan_dataset_columns.py
```
Running the scan before steps 1-2 have completed will just find no version subfolders (or hit stale/partial data), so don't uncomment those lines until then.

* To deactivate venv:
```bash
deactivate
```
