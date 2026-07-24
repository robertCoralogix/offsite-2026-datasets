#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "${BASH_SOURCE[0]}")"

echo "== offsite-2026-datasets setup =="

# --- Prerequisites ---
if ! command -v brew &> /dev/null; then
    echo "Homebrew not found. Install it first: https://brew.sh/"
    exit 1
fi

if ! command -v python3 &> /dev/null; then
    echo "Installing Python..."
    brew install python@3.14
fi

if ! command -v aws &> /dev/null; then
    echo "Installing AWS CLI..."
    brew install awscli
fi

# --- Python virtual env ---
if [ ! -d ".venv" ]; then
    echo "Creating virtual env..."
    python3 -m venv .venv
fi

source .venv/bin/activate
pip install -q -r create_tco/requirements.txt -r background_queries/requirements.txt -r parquet_columns/requirements.txt
echo "Python deps installed."

# --- .env file ---
if [ ! -f ".env" ]; then
    cp model.env .env
    echo "Created .env from model.env - fill in the values below before running any script."
else
    echo ".env already exists, leaving it as is."
fi

# --- AWS login check ---
if aws sts get-caller-identity &> /dev/null; then
    echo "AWS: already authenticated."
else
    echo "AWS: not authenticated yet. Log in to the account with your S3 archive bucket (see README step 4) before running the parquet_columns scripts."
fi

cat <<'EOF'

Setup done. Still needs manual action from you:
  1. In Coralogix: Data Flow > Dataspace Management > create the 4 datasets listed in the README.
  2. In Coralogix: enable write access for those datasets under the System Tab.
  3. Fill in the API keys/region/bucket values in .env (created from model.env).
  4. Log in to AWS if the check above says you're not authenticated.

Then activate the venv in new shells with:
  source .venv/bin/activate
EOF
