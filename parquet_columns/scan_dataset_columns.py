import io
import json
import os
import struct

import boto3
import fastparquet
from dotenv import load_dotenv

load_dotenv()

BUCKET = os.environ["S3_ARCHIVE_BUCKET"]
REGION = os.environ["S3_ARCHIVE_REGION"]
DATASPACE_PREFIX = "cx/format=wide-parquet-v1/dataspace=default/"
PARQUET_MAGIC = b"PAR1"

DATASETS = [
    "datasets_2026_backend",
    "datasets_2026_security",
    "datasets_2026_rum",
    "rum.events",
]

OUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "columns.json")

s3 = boto3.client("s3", region_name=REGION)
list_calls = 0
get_calls = 0
bytes_read = 0


def list_subfolders(prefix):
    global list_calls
    list_calls += 1
    resp = s3.list_objects_v2(Bucket=BUCKET, Prefix=prefix, Delimiter="/")
    return [p["Prefix"] for p in resp.get("CommonPrefixes", [])]


def list_files(prefix):
    global list_calls
    list_calls += 1
    resp = s3.list_objects_v2(Bucket=BUCKET, Prefix=prefix)
    keys = [obj["Key"] for obj in resp.get("Contents", [])]
    return [
        key for key in keys
        if key.endswith(".parquet") and "/_index/" not in key and "/_manifest/" not in key
    ]


def read_columns(parquet_leaf):
    # Parquet stores its schema in a footer at the end of the file, so we only need
    # 2 ranged GETs: last 8 bytes to learn the footer length, then the footer itself.
    global get_calls, bytes_read

    tail_resp = s3.get_object(Bucket=BUCKET, Key=parquet_leaf, Range="bytes=-8")
    tail = tail_resp["Body"].read()
    size = int(tail_resp["ContentRange"].rsplit("/", 1)[1])
    get_calls += 1

    footer_len, magic = struct.unpack("<I4s", tail)
    if magic != PARQUET_MAGIC:
        raise ValueError(f"{parquet_leaf}: not a parquet file (bad trailing magic)")

    footer_start = size - 8 - footer_len
    footer = s3.get_object(
        Bucket=BUCKET, Key=parquet_leaf, Range=f"bytes={footer_start}-{size - 9}"
    )["Body"].read()
    get_calls += 1

    minimal_file = PARQUET_MAGIC + footer + tail
    # pyarrow's ParquetFile eagerly decodes the embedded "ARROW:schema" IPC
    # blob on open() and blows up here with a corrupted/truncated blob, even
    # though the native Parquet schema in the footer is perfectly valid.
    # fastparquet reads the native schema directly and ignores that blob.
    pf = fastparquet.ParquetFile(io.BytesIO(minimal_file))
    bytes_read += len(tail) + len(footer)
    return {name: str(dtype) for name, dtype in pf.dtypes.items()}


if __name__ == "__main__":
    results = {}

    print(DATASPACE_PREFIX)
    for dataset_prefix in list_subfolders(DATASPACE_PREFIX):
        print(f"  {dataset_prefix.removeprefix(DATASPACE_PREFIX)}")

    for dataset in DATASETS:
        dataset_prefix = f"{DATASPACE_PREFIX}dataset={dataset}/version=1/"
        print(f"\n{dataset_prefix}")
        columns = {}

        for team_prefix in list_subfolders(dataset_prefix):
            print(f"  {team_prefix.removeprefix(dataset_prefix)}")

            for date_prefix in list_subfolders(team_prefix):
                print(f"    {date_prefix.removeprefix(team_prefix)}")

                for hour_prefix in list_subfolders(date_prefix):
                    print(f"      {hour_prefix.removeprefix(date_prefix)}")

                    for file_key in list_files(hour_prefix):
                        file_columns = read_columns(file_key)
                        columns.update(file_columns)
                        print(f"        {file_key.removeprefix(hour_prefix)}: {len(file_columns)} columns")

        results[dataset] = dict(sorted(columns.items()))

    with open(OUT_FILE, "w") as f:
        json.dump(results, f, indent=2)

    # eu-north-1 (Stockholm) pricing, confirmed via the AWS Price List API:
    # pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonS3/current/eu-north-1/index.json
    list_cost = (list_calls / 1000) * 0.005
    get_cost = (get_calls / 1000) * 0.0004
    transfer_cost = (bytes_read / 1e9) * 0.09
    total_cost = list_cost + get_cost + transfer_cost

    print(f"\nSaved columns to {OUT_FILE}")
    print(f"LIST calls: {list_calls}, GET calls: {get_calls}, bytes read: {bytes_read}")
    print(f"Estimated cost: ${total_cost:.6f} (list ${list_cost:.6f} + get ${get_cost:.6f} + transfer ${transfer_cost:.6f})")
