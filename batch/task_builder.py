# Generates list of classification tasks

import json
from prompts import PROMPTS
from batch.schemas import DWARF_CLASS_SCHEMA

CLASSIFICATION_PROMPT = "Classify the candidate image below:"

def make_task(index: int, image_url: str, prompt_text: str, model: str):
    messages = [
        {
            "role": "system",
            "content": prompt_text,
        },
        {
            "role": "user",
            "content": [
                {
                    "type": "text",
                    "text": CLASSIFICATION_PROMPT
                },
                {
                    "type": "image_url",
                    "image_url": {
                        "url": image_url
                    }
                }
            ]
        }
    ]

    task = {
        "custom_id": f"classification_task_{index}",
        "method": "POST",
        "url": "/v1/chat/completions",
        "body": {
            "model": model,
            "messages": messages,
            "response_format": {
                "type": "json_schema",
                "json_schema": DWARF_CLASS_SCHEMA
            }
        }
    }
    return task

def build_tasks(records, prompt_version: str, model: str):
    if prompt_version not in PROMPTS:
        raise ValueError(
            f"Unknown prompt_version '{prompt_version}'. "
            f"Choose from {list(PROMPTS.keys())}"
        )

    prompt_text = PROMPTS[prompt_version]

    tasks = []
    for idx, item in enumerate(records):
        image_url = item["location"]
        tasks.append(
            make_task(
                index=idx,
                image_url=image_url,
                prompt_text=prompt_text,
                model=model,
            )
        )
    return tasks

def save_tasks_jsonl(tasks, output_file):
    with open(output_file, "w") as f:
        for task in tasks:
            f.write(json.dumps(task) + "\n")