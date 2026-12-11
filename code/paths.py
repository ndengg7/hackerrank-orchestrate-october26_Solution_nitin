"""Resolve repository and dataset paths from this package."""

from pathlib import Path

CODE_DIR = Path(__file__).resolve().parent
REPO_ROOT = CODE_DIR.parent
DATASET_DIR = REPO_ROOT / "dataset"
DELETION_REQUESTS_PATH = DATASET_DIR / "deletion_requests.csv"
OUTPUT_PATH = REPO_ROOT / "output.csv"
