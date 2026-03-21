import json
from pathlib import Path
from config import DATASET_PATHS

def load_jsonl(path: Path):
    rows = []
    with open(path, "r") as f:
        for line in f:
            rows.append(json.loads(line))
    return rows

def load_dataset(dataset_name: str):
    if dataset_name not in DATASET_PATHS:
        raise ValueError(
            f"Unknown dataset '{dataset_name}'. "
            f"Choose from {list(DATASET_PATHS.keys())}"
        )
    return load_jsonl(DATASET_PATHS[dataset_name])