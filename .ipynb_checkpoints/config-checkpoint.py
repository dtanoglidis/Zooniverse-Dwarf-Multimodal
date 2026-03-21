from pathlib import Path

# OpenAI API Key
OPENAI_API_KEY = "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"

BASE_DIR = Path(__file__).resolve().parent

DATA_DIR = BASE_DIR / "JSONL_Files" / "sample_records"
EXPERIMENTS_DIR = BASE_DIR / "experiments"

DATASET_PATHS = {
    "real": DATA_DIR / "subjects_records_real_gals.jsonl",
    "simulated": DATA_DIR / "subjects_records_simulated_gals.jsonl",
    "survey_all": DATA_DIR / "subjects_records_survey_cands.jsonl",
    "survey_sample": DATA_DIR / "subjects_records_survey_cands_random.jsonl",
}

DEFAULT_MODEL = "gpt-5-mini"
DEFAULT_COMPLETION_WINDOW = "24h"