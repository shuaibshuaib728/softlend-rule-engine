import pytest
from app.core_engine import RuleEngine

@pytest.fixture
def engine():
    return RuleEngine()

def test_gap_analysis_all_rules_firing(engine):
    bad_credit_profile = {
        "customer_id": "TEST_01",
        "credit_utilisation_pct": 85.0,  
        "missed_payments_12m": 3,    
        "written_off_accounts": 1,        
        "credit_age_months": 12,         
        "hard_enquiries_6m": 5           
    }
    results = engine.run_gap_analysis(bad_credit_profile)
    
    assert len(results) == 5
    assert results[0]["impact"] == "high"
    assert results[-1]["impact"] == "medium"

def test_gap_analysis_zero_gaps(engine):
    perfect_credit_profile = {
        "customer_id": "TEST_02",
        "credit_utilisation_pct": 12.0,
        "missed_payments_12m": 0,
        "written_off_accounts": 0,
        "credit_age_months": 72,
        "hard_enquiries_6m": 0
    }
    results = engine.run_gap_analysis(perfect_credit_profile)
    assert len(results) == 0

def test_gap_analysis_template_substitution(engine):
    profile = {
        "customer_id": "TEST_03",
        "credit_utilisation_pct": 87.0, 
        "missed_payments_12m": 0,
        "written_off_accounts": 0,
        "credit_age_months": 48,
        "hard_enquiries_6m": 0
    }
    results = engine.run_gap_analysis(profile)
    assert len(results) == 1
    assert "87" in results[0]["action"]
    assert "{current_value}" not in results[0]["action"]


def test_eligibility_approved(engine):
    qualified_customer = {
        "customer_id": "TEST_04",
        "age": 30,
        "cibil_score": 780,
        "monthly_income": 80000,
        "existing_emis": 20000,
        "foir": 0.25,                 
        "requested_amount": 400000,    
        "employment_type": "salaried",
        "written_off_accounts": 0
    }
    result = engine.run_eligibility_evaluation(qualified_customer)
    assert result["eligible"] is True
    assert result["risk_score"] == 0
    assert len(result["fail_reasons"]) == 0

def test_eligibility_rejected_with_weights(engine):
    risky_customer = {
        "customer_id": "TEST_05",
        "age": 19,                  
        "cibil_score": 600,           
        "monthly_income": 40000,
        "existing_emis": 10000,
        "foir": 0.25,               
        "requested_amount": 100000,
        "employment_type": "student",
        "written_off_accounts": 0
    }
    result = engine.run_eligibility_evaluation(risky_customer)
    assert result["eligible"] is False
    assert result["risk_score"] == 60
    assert len(result["fail_reasons"]) == 3

def test_engine_handles_missing_fields_gracefully(engine):
    corrupted_profile = {
        "customer_id": "TEST_06"
    }

    gap_result = engine.run_gap_analysis(corrupted_profile)
    eligibility_result = engine.run_eligibility_evaluation(corrupted_profile)
    
    assert isinstance(gap_result, list)
    assert eligibility_result["eligible"] is False