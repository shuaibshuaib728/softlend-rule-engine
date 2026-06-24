import json
import sys
import argparse
from app.core_engine import RuleEngine

def main():
    parser = argparse.ArgumentParser(description="Softlend Rule Engine CLI Execution")
    parser.add_argument("--mode", required=True, choices=["gap_analysis", "eligibility"])
    parser.add_argument("--input", required=True, help="Path to input customer JSON file")
    
    args = parser.parse_args()
    engine = RuleEngine()

    try:
        with open(args.input, "r") as f:
            raw_data = json.load(f)
    except Exception as e:
        print(json.dumps({"error": f"Failed to read file: {str(e)}"}, indent=2))
        sys.exit(1)

    if args.mode == "gap_analysis":
        raw_gaps = engine.run_gap_analysis(raw_data)
        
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
                "action": gap.get("action","")
            })
            
        output_payload = {
            "customer_id": raw_data.get("customer_id", "UNKNOWN"),
            "mode": "gap_analysis",
            "gaps_found": len(formatted_gaps),
            "total_potential_score_gain": total_potential_gain,
            "gaps": formatted_gaps
        }
        
        print(json.dumps(output_payload, indent=2))
        sys.exit(0)

    elif args.mode == "eligibility":
        import yaml
        import os
        result = engine.run_eligibility_evaluation(raw_data)
        raw_fails = result.get("fail_reasons", [])
        
        rule_keywords = {
            "age": ["Age"],
            "cibil_score": ["CIBIL"],
            "foir": ["FOIR"],
            "employment_type": ["Employment"],
            "no_written_off_accounts": ["written-off"],
            "loan_amount_cap": ["amount", "multiplier"]
        }
        
        failed_rules = {
            rule_id: any(kw in error_str for error_str in raw_fails for kw in keywords)
            for rule_id, keywords in rule_keywords.items()
        }
        
        clean_fail_ids = [rule_id for rule_id, failed in failed_rules.items() if failed]
        
        try:
            base_dir = os.path.dirname(os.path.abspath(__file__))
            
            yaml_path = os.path.join(base_dir, "config", "rules.yaml")
            
            with open(yaml_path, "r") as yf:
                rules_config = yaml.safe_load(yf)
            
            yaml_rules = rules_config.get("eligibility_rules", [{}])[0].get("rules", [])
            
            weight_map = {r.get("id"): float(r.get("weight", 0.0)) for r in yaml_rules}
            
            sum_failed_weights = sum(weight_map.get(rid, 0.0) for rid in clean_fail_ids)
            sum_total_weights = sum(weight_map.values())
            
            if sum_total_weights > 0:
                calculated_risk_score = int(round((sum_failed_weights / sum_total_weights) * 100))
            else:
                calculated_risk_score = 0
                
        except Exception as e:
            print(f"Risk Score Calculation Debug Warning: {str(e)}", file=sys.stderr)
            calculated_risk_score = 0

        output_payload = {
            "customer_id": raw_data.get("customer_id", "UNKNOWN"),
            "mode": "eligibility",
            "eligible": len(clean_fail_ids) == 0,
            "risk_score":calculated_risk_score,
            "rules": [
                {"rule": "age", "passed": not failed_rules["age"]},
                {
                    "rule": "cibil_score", 
                    "passed": not failed_rules["cibil_score"],
                    **({"reason": f"Score {raw_data.get('cibil_score')} is below threshold"} if failed_rules["cibil_score"] else {})
                },
                {"rule": "foir", "passed": not failed_rules["foir"]},
                {"rule": "employment_type", "passed": not failed_rules["employment_type"]},
                {"rule": "no_written_off_accounts", "passed": not failed_rules["no_written_off_accounts"]},
                {"rule": "loan_amount_cap", "passed": not failed_rules["loan_amount_cap"]}
            ],
            "fail_reasons": clean_fail_ids,
            "next_step": "Improve CIBIL score by at least 30 points. See gap analysis report." if failed_rules["cibil_score"] else "Proceed with processing."
        }
        
        print(json.dumps(output_payload, indent=2))
        sys.exit(0)

if __name__ == "__main__":
    main()