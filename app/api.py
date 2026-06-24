from fastapi import FastAPI, HTTPException, status, Body
from app.schemas import APIAnalyseRequest
from app.core_engine import RuleEngine

app = FastAPI(
    title="Softlend Configurable Rule Engine API",
    description="Production-grade rule validation service for fintech credit evaluation tracking.",
    version="1.0.0"
)

try:
    engine = RuleEngine()
except Exception as e:
    raise RuntimeError(f"Initialization Failed: Could not load rule engine configurations. Details: {e}")


@app.get("/health", status_code=status.HTTP_200_OK, tags=["System Monitoring"])
async def health_check():
    return {"status": "healthy", "service": "softlend-rule-engine"}


@app.post("/analyse", status_code=status.HTTP_200_OK, tags=["Rule Processing Operations"])
async def analyze_customer_profile(request: APIAnalyseRequest=Body(...,embed=False)):
    customer_payload = request.payload
    sanitized_data_dict = customer_payload.to_dict_with_derived_metrics()

    try:
        if request.mode == "gap_analysis":
            raw_gaps = engine.run_gap_analysis(sanitized_data_dict)
            
            impact_weight = {"high": 3, "medium": 2, "low": 1}
            sorted_gaps = sorted(
                raw_gaps,
                key=lambda x: (impact_weight.get(x.get("impact", "low"), 0), x.get("estimated_score_gain", 0)),
                reverse=True
            )
            
            formatted_gaps = []
            total_potential_gain = 0
            for gap in sorted_gaps:
                total_potential_gain += gap.get("estimated_score_gain", 0)
                formatted_gaps.append({
                    "id": gap.get("id"),
                    "impact": gap.get("impact"),
                    "estimated_score_gain": gap.get("estimated_score_gain"),
                    "action": gap.get("action", "")
                })
                
            return {
                "customer_id": customer_payload.customer_id,
                "mode": "gap_analysis",
                "gaps_found": len(formatted_gaps),
                "total_potential_score_gain": total_potential_gain,
                "gaps": formatted_gaps
            }

        elif request.mode == "eligibility":
            import os
            import yaml
            result = engine.run_eligibility_evaluation(sanitized_data_dict)
            raw_fails = result.get("fail_reasons", [])
            
            rule_keywords = {
                "cibil_score": ["CIBIL"],
                "foir": ["FOIR"],
                "loan_amount_cap": ["amount", "multiplier"],
                "age": ["Age"],
                "employment_type": ["Employment"],
                "no_written_off_accounts": ["written-off"]
            }
            
            failed_rules = {
                rule_id: any(kw in error_str for error_str in raw_fails for kw in keywords)
                for rule_id, keywords in rule_keywords.items()
            }
            
            clean_fail_ids = [rule_id for rule_id, failed in failed_rules.items() if failed]

            try:
                base_dir = os.path.dirname(os.path.abspath(__file__))
                yaml_path = os.path.join(os.path.dirname(base_dir), "config", "rules.yaml")
                
                with open(yaml_path, "r") as yf:
                    rules_config = yaml.safe_load(yf)
                
                yaml_rules = rules_config.get("eligibility_rules", [{}])[0].get("rules", [])
                weight_map = {r.get("id"): float(r.get("weight", 0.0)) for r in yaml_rules}
                
                sum_failed_weights = sum(weight_map.get(rid, 0.0) for rid in clean_fail_ids)
                sum_total_weights = sum(weight_map.values())
                
                calculated_risk_score = int(round((sum_failed_weights / sum_total_weights) * 100)) if sum_total_weights > 0 else 0
            except Exception:
                calculated_risk_score = 0

            return {
                "customer_id": customer_payload.customer_id,
                "mode": "eligibility",
                "eligible": len(clean_fail_ids) == 0,
                "risk_score":calculated_risk_score,
                "rules": [
                    {"rule": "age", "passed": not failed_rules["age"]},
                    {
                        "rule": "cibil_score", 
                        "passed": not failed_rules["cibil_score"],
                        **({"reason": f"Score {sanitized_data_dict.get('cibil_score')} is below threshold"} if failed_rules["cibil_score"] else {})
                    },
                    {"rule": "foir", "passed": not failed_rules["foir"]},
                    {"rule": "employment_type", "passed": not failed_rules["employment_type"]},
                    {"rule": "no_written_off_accounts", "passed": not failed_rules["no_written_off_accounts"]},
                    {"rule": "loan_amount_cap", "passed": not failed_rules["loan_amount_cap"]}
                ],
                "fail_reasons": clean_fail_ids,
                "next_step": "Improve CIBIL score by at least 30 points. See gap analysis report." if failed_rules["cibil_score"] else "Proceed with processing."
            }

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"An error occurred during rule execution engine cycles: {str(e)}"
        )