import json
from pathlib import Path
from openai import OpenAI

from config import OPENAI_API_KEY
from config import EXPERIMENTS_DIR, DEFAULT_MODEL, DEFAULT_COMPLETION_WINDOW
from batch.datasets import load_dataset
from batch.task_builder import build_tasks, save_tasks_jsonl

# Keep this close to your work notebook logic
MAX_BYTES = 190 * 1024 * 1024

def _ensure_exp_dir(exp_name: str) -> Path:
    exp_dir = EXPERIMENTS_DIR / exp_name
    exp_dir.mkdir(parents=True, exist_ok=True)
    return exp_dir


def _meta_path(exp_name: str) -> Path:
    return EXPERIMENTS_DIR / exp_name / f"{exp_name}__meta.json"


def _save_meta(meta: dict, exp_name: str):
    with open(_meta_path(exp_name), "w") as f:
        json.dump(meta, f, indent=2)


def _load_meta(exp_name: str):
    meta_path = _meta_path(exp_name)
    if not meta_path.exists():
        raise FileNotFoundError(f"No metadata found for exp_name='{exp_name}'")
    with open(meta_path, "r") as f:
        return json.load(f)

    
    
def split_jsonl(path: Path, exp_name: str):
    """
    Split a JSONL file into smaller parts if needed.
    Returns a list of part file paths.
    """
    parts = []
    part = 1
    current_size = 0
    out = None

    part_prefix = path.parent / f"{exp_name}__tasks"

    with open(path, "rb") as f:
        for line in f:
            if out is None or current_size + len(line) > MAX_BYTES:
                if out:
                    out.close()

                part_path = Path(f"{part_prefix}.part{part}.jsonl")
                parts.append(part_path)
                out = open(part_path, "wb")
                current_size = 0
                part += 1

            out.write(line)
            current_size += len(line)

    if out:
        out.close()

    return parts


def submit_batches(files, completion_window: str = DEFAULT_COMPLETION_WINDOW):
    """
    Uploads files and submits one batch per file.
    Returns a list of batch info dictionaries.
    """
    client = OpenAI(api_key=OPENAI_API_KEY)
    batch_infos = []

    for file_path in files:
        uploaded = client.files.create(
            file=open(file_path, "rb"),
            purpose="batch"
        )

        batch = client.batches.create(
            input_file_id=uploaded.id,
            endpoint="/v1/chat/completions",
            completion_window=completion_window
        )

        batch_infos.append({
            "input_file": str(file_path),
            "input_file_id": uploaded.id,
            "batch_id": batch.id,
        })

    return batch_infos


def submit_batch(
    prompt_version: str,
    dataset: str,
    model: str = DEFAULT_MODEL,
    exp_name: str = "default_experiment",
    completion_window: str = DEFAULT_COMPLETION_WINDOW,
):
    """
    Main user-facing function:
    1. load dataset
    2. build tasks
    3. save master tasks file
    4. split if needed
    5. submit one or more batch jobs
    6. save metadata
    """
    exp_dir = _ensure_exp_dir(exp_name)

    master_tasks_file = exp_dir / f"{exp_name}__tasks.jsonl"

    records = load_dataset(dataset)
    tasks = build_tasks(records, prompt_version=prompt_version, model=model)
    save_tasks_jsonl(tasks, master_tasks_file)

    part_files = split_jsonl(master_tasks_file, exp_name=exp_name)

    batch_infos = submit_batches(part_files, completion_window=completion_window)

    meta = {
        "exp_name": exp_name,
        "prompt_version": prompt_version,
        "dataset": dataset,
        "model": model,
        "n_records": len(records),
        "n_tasks": len(tasks),
        "master_tasks_file": str(master_tasks_file),
        "task_part_files": [str(p) for p in part_files],
        "batches": batch_infos,
    }
    _save_meta(meta, exp_name)

    return {
        "exp_name": exp_name,
        "n_tasks": len(tasks),
        "n_parts": len(part_files),
        "batch_ids": [x["batch_id"] for x in batch_infos],
        "task_part_files": [str(p) for p in part_files],
    }


def check_status(exp_name: str):
    """
    Check status for all batches attached to one experiment.
    """
    client = OpenAI(api_key=OPENAI_API_KEY)
    meta = _load_meta(exp_name)

    statuses = []
    for batch_info in meta["batches"]:
        bid = batch_info["batch_id"]
        batch = client.batches.retrieve(bid)

        statuses.append({
            "batch_id": bid,
            "input_file": batch_info["input_file"],
            "status": batch.status,
            "output_file_id": getattr(batch, "output_file_id", None),
            "error_file_id": getattr(batch, "error_file_id", None),
            "request_counts": getattr(batch, "request_counts", None),
        })

    return statuses


def cancel_batch(exp_name: str):
    """
    Cancel all active (non-terminal) batches associated with an experiment.
    """
    client = OpenAI(api_key=OPENAI_API_KEY)
    meta = _load_meta(exp_name)

    cancelled = []

    for batch_info in meta["batches"]:
        batch_id = batch_info["batch_id"]
        batch = client.batches.retrieve(batch_id)

        # Only cancel if not already finished
        if batch.status not in {"completed", "failed", "cancelled", "expired"}:
            client.batches.cancel(batch_id)
            cancelled.append(batch_id)

    return {
        "exp_name": exp_name,
        "cancelled_batch_ids": cancelled,
        "n_cancelled": len(cancelled),
    }