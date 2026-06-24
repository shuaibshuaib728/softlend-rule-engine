# Softlend Configurable Rule Engine:

A production-grade, configuration-driven rule validation system designed for fintech credit evaluation tracking. This project contains two primary functional pipelines modeled on actual production infrastructure at Softlend: Credit Gap Analysis and Global Loan Eligibility Evaluation.

The entire engine is completely data-driven; adding, modifying, or deleting evaluation rules requires zero code changes, aligning perfectly with the core project requirements.

## 🛠 Project Architecture & Directory Structure

The repository follows a clean, decoupled design pattern separating the command-line entry points, application schemas, core analytical engine logic, and configurations:

SOFTLEND-RULE-ENGINE/
├── app/
│   ├── __init__.py
│   ├── api.py            # FastAPI Application Layer (Bonus Web Service)
│   ├── core_engine.py    # Main evaluation logic and operator handlers
│   └── schemas.py        # Pydantic data validation and derived matrix properties
├── config/
│   └── rules.yaml        # Configuration file containing all rule thresholds and weights
├── tests/
│   └── test_engine.py    # Automated test suite (Pytest framework)
├── engine.py             # Main CLI execution script entry point
├── requirements.txt      # Project dependencies
└── sample.json           # Sample customer profile data payload

## Setup and Execution Guide

### 1. Prerequisites and Installation 
Install the project package dependencies using your active virtual environment:

Plaintext
pip install -r requirements.txt

### 2. Running via Command-Line Interface (CLI)
The script accepts data parameters via JSON file configurations passing flags to coordinate operations:

#### Execution Mode A: Gap Analysis:
Plaintext
python engine.py --mode gap_analysis --input sample.json

#### Execution Mode B: Eligibility Evaluation:
Plaintext
python engine.py --mode eligibility --input sample.json

### 3. Running as a Web API (Bonus Service)
You can launch a production-grade live web service using uvicorn to interact with your system via standard HTTP requests:

Plaintext
uvicorn app.api:app --reload --host 127.0.0.1 --port 8000 

Interactive API Documentation (Swagger UI): Navigate to http://127.0.0.1:8000/docs

Health Check Endpoint: GET http://127.0.0.1:8000/health 

Sample API Request Payload (POST /analyse) - Mode: Gap Analysis
JSON
{
  "mode": "gap_analysis",
  "payload": {
    "customer_id": "C001",
    "credit_utilisation_pct": 87,
    "missed_payments_12m": 2,
    "written_off_accounts": 0,
    "credit_age_months": 14,
    "hard_enquiries_6m": 2
  }
}

Sample API Request Payload (POST /analyse) - Mode: Eligibility Evaluation
JSON
{
  "mode": "eligibility",
  "payload": {
    "customer_id": "C001",
    "age": 29,
    "cibil_score": 620,
    "monthly_income": 60000,
    "existing_emis": 15000,
    "employment_type": "salaried",
    "written_off_accounts": 0,
    "requested_amount": 400000
  }
}

## Extending Rules (Zero-Code Modification)
To change credit policies or incorporate fresh compliance checks, you do not need to modify any Python scripts. Simply open config/rules.yaml and append entries directly:

#### Example: Adding a New Gap Rule
YAML
- id: "excessive_hard_enquiries"
  field: "hard_enquiries_6m"
  operator: "gt"
  value: 5
  impact: "high"
  estimated_score_gain: 20
  action_template: "Hold off on loan queries; you have {current_value} enquiries recorded."


## Testing Infrastructure

The automated testing module utilizes pytest to include comprehensive validations safeguarding operations across execution pipelines matching the 6 required evaluation briefs:

Scenario 1: Complete activation checks where all gap criteria are triggered.

Scenario 2: Clear clean-record configurations evaluating empty asset arrays.

Scenario 3: String template interpolation checks handling runtime parameter injections.

Scenario 4: Seamless pass states checking functional parameters across criteria lists.

Scenario 5: Multi-failure checks calculating structural risk allocations simultaneously.

Scenario 6: Edge-case boundary validation handling missing or custom business criteria.


#### To execute the test suite, run:

Plaintext
 python -m pytest -v
