"""
Command-line interface for the Power BI Data Loader.

Subcommands:
  fetch       Preload existing FRED data then fetch any missing data up to last month.
  import-tax  Import and transform a TN Monthly Tax CSV file.
  merge       Merge the FRED and TN tax datasets into the final Power BI file.
  run-all     Run fetch, import-tax, and merge in sequence.

Examples:
  python cli.py fetch
  python cli.py fetch --start-year 2020
  python cli.py import-tax path/to/taxes.csv
  python cli.py merge
  python cli.py run-all path/to/taxes.csv --start-year 2020
"""

import argparse
import sys
from datetime import datetime as dt
import os

from PowerBIDataLoader import DataLoader


def default_start_year():
    return str(dt.now().year - 7)


# ---------------------------------------------------------------------------
# Subcommand handlers
# ---------------------------------------------------------------------------

def cmd_fetch(args, loader: DataLoader):
    print("\n=== Preloading existing FRED data ===")
    err, filefound = loader.preload_existing_fred_data()
    if not filefound:
        print(f"[INFO] {loader.fred_preload_data_message}")
    elif err:
        print(f"[WARN] {loader.fred_preload_data_message}")
    else:
        print(f"[OK]   {loader.fred_preload_data_message}")

    for name, status in loader.fred_series_statuses.items():
        print(f"       {name}: {status}")

    print(f"\n=== Fetching FRED data from {args.start_year} to present ===")
    loader.fetch_all_fred_data(start_year=args.start_year)

    print("\n=== Series statuses after fetch ===")
    for name, status in loader.fred_series_statuses.items():
        print(f"  {name}: {status}")


def cmd_import_tax(args, loader: DataLoader):
    print(f"\n=== Importing TN Monthly Tax file: {args.tax_file} ===")
    err, message = loader.transform_tn_monthly_taxes_data(args.tax_file, start_year=args.start_year)
    if err:
        print(f"[ERROR] {message}")
        sys.exit(1)
    print(f"[OK]   {message}")
    print(f"       {loader.tn_monthly_tax_state_status}")
    print(f"       {loader.tn_monthly_tax_local_status}")


def cmd_merge(args, loader: DataLoader):
    print("\n=== Preloading existing TN Monthly Tax data ===")
    err, filefound = loader.preload_existing_tn_monthly_tax_data()
    if not filefound:
        print(f"[ERROR] {loader.tn_monthly_tax_preload_data_message}")
        print("        Run 'import-tax' first.")
        sys.exit(1)
    elif err:
        print(f"[ERROR] {loader.tn_monthly_tax_preload_data_message}")
        sys.exit(1)
    else:
        print(f"[OK]   {loader.tn_monthly_tax_preload_data_message}")

    print("\n=== Merging sources ===")
    err = loader.merge_sources()
    if err:
        print(f"[ERROR] {loader.merged_sources_status}")
        sys.exit(1)
    print(f"[OK]   {loader.merged_sources_status}")


def cmd_run_all(args, loader: DataLoader):
    cmd_fetch(args, loader)
    cmd_import_tax(args, loader)
    # Tax data already in memory from import-tax step; skip preload in merge
    print("\n=== Merging sources ===")
    err = loader.merge_sources()
    if err:
        print(f"[ERROR] {loader.merged_sources_status}")
        sys.exit(1)
    print(f"[OK]   {loader.merged_sources_status}")


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        prog="cli.py",
        description="Power BI Econ Dashboard Data Loader — command-line interface",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # -- fetch ---------------------------------------------------------------
    p_fetch = subparsers.add_parser("fetch", help="Fetch latest FRED data")
    p_fetch.add_argument(
        "--start-year",
        default=default_start_year(),
        help=f"Earliest year to fetch (default: {default_start_year()})",
    )

    # -- import-tax ----------------------------------------------------------
    p_tax = subparsers.add_parser("import-tax", help="Import TN Monthly Tax CSV")
    p_tax.add_argument("tax_file", help="Path to the TN Monthly Tax CSV file")
    p_tax.add_argument(
        "--start-year",
        default=default_start_year(),
        help=f"Earliest year to include (default: {default_start_year()})",
    )

    # -- merge ---------------------------------------------------------------
    subparsers.add_parser("merge", help="Merge FRED and TN tax data into final file")

    # -- run-all -------------------------------------------------------------
    p_all = subparsers.add_parser("run-all", help="Run fetch, import-tax, and merge in sequence")
    p_all.add_argument("tax_file", help="Path to the TN Monthly Tax CSV file")
    p_all.add_argument(
        "--start-year",
        default=default_start_year(),
        help=f"Earliest year to fetch/include (default: {default_start_year()})",
    )

    return parser


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    os.makedirs('data/powerbi_friendly_exports', exist_ok=True)
    parser = build_parser()
    args = parser.parse_args()

    loader = DataLoader()

    dispatch = {
        "fetch": cmd_fetch,
        "import-tax": cmd_import_tax,
        "merge": cmd_merge,
        "run-all": cmd_run_all,
    }
    dispatch[args.command](args, loader)


if __name__ == "__main__":
    main()
