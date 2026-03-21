# Classify Dwarf Galaxy Candidates with Large Multimodal Models

Code for running experiments of Dwarf Galaxy candidates classification using multiple openAI models.

For a quick start check the `Example_Run_Analysis` Jupyter Notebook

### Requirements: 
`openai == 2.28.0` 
You also need to generate an OPENAI_API_KEY and include it in the `config.py` file as `OPENAI_API_KEY = "...your key here"`

## Structure

```
Zooniverse-Dwarf-Multimodal/
│
├── Example_Run_Analysis.ipynb
│  
│
├── prompts.py
├── get_zooniverse_all.py       # This is used to generate the sample records in JSONL_Files - needs to run if you need to query zooniverse API 
├── config.py
│
├── batch/
│   ├── __init__.py
│   ├── schemas.py
│   ├── datasets.py
│   ├── tasks.py
│   ├── submit.py
│   └── retrieve.py
│
├── JSONL_Files/
│   └── sample_records/
│       ├── subjects_records_real_gals.jsonl
│       ├── subjects_records_simulated_gals.jsonl
│       ├── subjects_records_survey_cands.jsonl
│       └── subjects_records_survey_cands_random.jsonl
│
└── experiments/ 
    └── <exp_name>/                  # These are generated for each experiment we run
        ├── <exp_name>__meta.json
        ├── <exp_name>__tasks.jsonl
        ├── <exp_name>__results_raw.jsonl
        ├── <exp_name>__results_failed_raw.jsonl
        ├── <exp_name>__results.csv
        └── <exp_name>__results.parquet
```

