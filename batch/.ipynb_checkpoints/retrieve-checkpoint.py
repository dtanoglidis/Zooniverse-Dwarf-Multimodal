import json
from pathlib import Path
import pandas as pd
from openai import OpenAI

from config import OPENAI_API_KEY
from config import EXPERIMENTS_DIR
from batch.datasets import load_dataset
from batch.submit import _load_meta, _save_meta, submit_batches


def _download_file(client, file_id: str, out_path: Path):
    content = client.files.content(file_id)
    with open(out_path, "wb") as f:
        f.write(content.read())


def _load_tasks(tasks_file: Path):
    tasks = []
    with open(tasks_file, "r") as f:
        for line in f:
            tasks.append(json.loads(line))
    return tasks


def _save_tasks_jsonl(tasks, output_file: Path):
    with open(output_file, "w") as f:
        for task in tasks:
            f.write(json.dumps(task) + "\n")


def _parse_result_jsonl(result_path: Path):
    rows = []
    with open(result_path, "r") as f:
        for line in f:
            obj = json.loads(line)

            custom_id = obj["custom_id"]
            response_text = obj["response"]["body"]["choices"][0]["message"]["content"]
            parsed = json.loads(response_text)

            rows.append({
                "id": custom_id,
                "label": parsed["label"],
                "score": parsed["score"],
                "justification": parsed["justification"],
            })
    return rows


def _extract_failed_custom_ids(error_path: Path):
    failed_ids = set()
    with open(error_path, "r") as f:
        for line in f:
            row = json.loads(line)
            if "custom_id" in row:
                failed_ids.add(row["custom_id"])
    return failed_ids


def download_outputs(exp_name: str):
    """
    Download output/error files for all completed batches in an experiment.
    """
    client = OpenAI(api_key=OPENAI_API_KEY)
    meta = _load_meta(exp_name)
    exp_dir = EXPERIMENTS_DIR / exp_name

    downloaded = []

    for batch_info in meta["batches"]:
        bid = batch_info["batch_id"]
        batch = client.batches.retrieve(bid)

        item = {
            "batch_id": bid,
            "status": batch.status,
            "output_path": None,
            "error_path": None,
        }

        if batch.status == "completed" and getattr(batch, "output_file_id", None):
            output_path = exp_dir / f"{exp_name}__{bid}__output.jsonl"
            _download_file(client, batch.output_file_id, output_path)
            item["output_path"] = str(output_path)

        if getattr(batch, "error_file_id", None):
            error_path = exp_dir / f"{exp_name}__{bid}__errors.jsonl"
            _download_file(client, batch.error_file_id, error_path)
            item["error_path"] = str(error_path)

        downloaded.append(item)

    return downloaded


def _resubmit_failed_tasks(exp_name: str, failed_ids):
    """
    Resubmit only failed tasks as a new batch part.
    """
    meta = _load_meta(exp_name)
    exp_dir = EXPERIMENTS_DIR / exp_name

    all_tasks = _load_tasks(Path(meta["master_tasks_file"]))

    failed_tasks = []
    failed_ids = set(failed_ids)

    for task in all_tasks:
        if task["custom_id"] in failed_ids:
            failed_tasks.append(task)

    if not failed_tasks:
        return None

    retry_index = 1
    existing_retry_files = list(exp_dir.glob(f"{exp_name}__retry*.jsonl"))
    if existing_retry_files:
        retry_index = len(existing_retry_files) + 1

    retry_file = exp_dir / f"{exp_name}__retry{retry_index}.jsonl"
    _save_tasks_jsonl(failed_tasks, retry_file)

    retry_batch_infos = submit_batches([retry_file])

    meta["batches"].extend(retry_batch_infos)
    _save_meta(meta, exp_name)

    return {
        "retry_file": str(retry_file),
        "retry_batch_ids": [x["batch_id"] for x in retry_batch_infos],
        "n_failed_tasks": len(failed_tasks),
    }


def retrieve_batch_results(exp_name: str, resubmit_failed: bool = True):
    """
    Main retrieval function:
    1. download all available outputs
    2. parse and concatenate
    3. detect failed tasks from error files
    4. optionally resubmit failed tasks
    5. merge results back with original dataset
    """
    exp_dir = EXPERIMENTS_DIR / exp_name
    meta = _load_meta(exp_name)

    download_outputs(exp_name)

    all_results = []
    all_failed_ids = set()

    output_files = sorted(exp_dir.glob(f"{exp_name}__*__output.jsonl"))
    error_files = sorted(exp_dir.glob(f"{exp_name}__*__errors.jsonl"))

    for output_file in output_files:
        all_results.extend(_parse_result_jsonl(output_file))

    for error_file in error_files:
        all_failed_ids.update(_extract_failed_custom_ids(error_file))

    completed_ids = {r["id"] for r in all_results}
    all_failed_ids = {x for x in all_failed_ids if x not in completed_ids}

    if all_failed_ids and resubmit_failed:
        retry_info = _resubmit_failed_tasks(exp_name, all_failed_ids)
        if retry_info is not None:
            print(
                f"Resubmitted {retry_info['n_failed_tasks']} failed tasks. "
                f"Run retrieve_batch_results('{exp_name}') again later."
            )
            return None

    records = load_dataset(meta["dataset"])
    df_records = pd.DataFrame(records)

    result_by_index = {}
    for r in all_results:
        idx = int(r["id"].split("_")[-1])
        result_by_index[idx] = r

    ordered_results = []
    for i in range(len(records)):
        if i in result_by_index:
            ordered_results.append(result_by_index[i])
        else:
            ordered_results.append({
                "id": f"classification_task_{i}",
                "label": None,
                "score": None,
                "justification": None,
            })

    df_results = pd.DataFrame(ordered_results)

    final_df = pd.concat(
        [
            df_results.drop(columns=["id"]).reset_index(drop=True),
            df_records.reset_index(drop=True),
        ],
        axis=1
    )

    csv_path = exp_dir / f"{exp_name}__results.csv"
    #parquet_path = exp_dir / f"{exp_name}__results.parquet"

    final_df.to_csv(csv_path, index=False)
    #final_df.to_parquet(parquet_path, index=False)

    return final_df