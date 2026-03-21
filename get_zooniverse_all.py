import json
import pandas as pd
import requests
import random 


# SET PARAMETERS
BASE = "https://www.zooniverse.org/api"
HEADERS = {"Accept": "application/vnd.api+json; version=1"}

FILEPATH = "JSONL_Files/sample_records/" # Output Filepath to save JSONL files
N_SAMPLE = 4000 # numbers of subset sample of survey candidates


def get_workflow(workflow_id: int) -> dict:
    r = requests.get(f"{BASE}/workflows/{workflow_id}", headers=HEADERS, timeout=30)
    r.raise_for_status()
    j = r.json()
    wf = j["workflows"][0] if "workflows" in j else j["workflow"]
    return wf


def list_subject_sets(project_id: int, page=1, page_size=50) -> dict:
    params = {
        "project_id": project_id,
        "page": page,
        "page_size": page_size
    }
    r = requests.get(f"{BASE}/subject_sets", headers=HEADERS, params=params, timeout=30)
    r.raise_for_status()
    return r.json()

# Function that lists subject in a given set
def list_subjects_in_set(subject_set_id: int, page=1, page_size=100) -> dict:
    params = {
        "subject_set_id": subject_set_id,
        "page": page,
        "page_size": page_size,
    }
    r = requests.get(f"{BASE}/subjects", headers=HEADERS, params=params, timeout=50)
    r.raise_for_status()
    return r.json()

# Extracts relevant information from a given record
def extract_subject_record(subj):
    return {
        "id": subj["id"],
        "filename": subj.get("metadata", {}).get("filename"),
        "location": list(subj.get("locations", [{}])[0].values())[0]
    }

# Extracts all records 
def extract_all_records(subject_set_id):
    # Initialize 
    subj_records = []
    page = 1
    page_size = 100
    
    while True:
        sjl = list_subjects_in_set(subject_set_id, page=page, page_size=page_size)
        subjects = sjl.get("subjects", [])
        
        if not subjects:
            break 
            
        for subj in subjects:
            rec = extract_subject_record(subj)
            subj_records.append(rec)
            
        page += 1
    
    return subj_records

def get_subject_set_id(subject_sets, display_name):

    for item in subject_sets:
        if item["display_name"] == display_name:
            return item["id"]

    return None


def main():
    """
    Main function that for the given workflow 
    gets and saves the records (id, filename, location (url))
    for: 
        - Real Galaxies
        - Simulated Galaxies
        - Survey Candidates
    """
    print("Starting the Candidate File Generation...")
    
    wf = get_workflow(29558)
    project_id = wf["links"]["project"]
    
    ss = list_subject_sets(project_id)
    subject_sets = ss.get("subject_sets", [])
    
    REAL_GALAXIES_SET_ID = int(get_subject_set_id(subject_sets, "08.05.25 Real Galaxies")) 
    SIMULATED_GALAXIES_SET_ID = int(get_subject_set_id(subject_sets, "08.05.25 Simulated Galaxies"))
    SURVEY_CANDIDATES_SET_ID = int(get_subject_set_id(subject_sets, "08.05.25 Survey Candidates"))
    
    # Get Records for all the sets
    # Real Galaxies
    records_real_gals = extract_all_records(REAL_GALAXIES_SET_ID)
    print("Getting Real Galaxies completed...",len(records_real_gals),"galaxies retrieved")
    # Simulated Galaxies
    records_simulated_gals = extract_all_records(SIMULATED_GALAXIES_SET_ID)
    print("Getting Simulated Galaxies completed...",len(records_simulated_gals),"galaxies retrieved")
    # Survey Candidates
    records_survey_cands = extract_all_records(SURVEY_CANDIDATES_SET_ID)
    print("Getting Survey Candidates completed...", len(records_survey_cands),"candidates retrieved")
    
    # Get random subset of the survey candidates, for faster experiments
    records_survey_cands_random = random.sample(records_survey_cands, N_SAMPLE)
    
    # Save all the records
    with open(FILEPATH+"subjects_records_real_gals.jsonl", "w") as f:
        for r in records_real_gals:
            f.write(json.dumps(r) + "\n")
        
    with open(FILEPATH+"subjects_records_simulated_gals.jsonl", "w") as f:
        for r in records_simulated_gals:
            f.write(json.dumps(r) + "\n")
        
    with open(FILEPATH+"subjects_records_survey_cands.jsonl", "w") as f:
        for r in records_survey_cands:
            f.write(json.dumps(r) + "\n")
            
    with open(FILEPATH+"subjects_records_survey_cands_random.jsonl", "w") as f:
        for r in records_survey_cands_random:
            f.write(json.dumps(r) + "\n")
    
    print("Process Completed!!!")
    
if __name__ == "__main__":
    main()