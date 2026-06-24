import yaml 
from typing import Dict,Any,List

def evaluate_operator(operator: str, data_val: Any, rule_val: Any, context: Dict[str, Any] = None) -> bool:

    if data_val is None:
        return False
    try:
        if operator == "gt":
            return float(data_val) > float(rule_val)
        elif operator == "lt":
            return float(data_val) < float(rule_val)
        elif operator == "gte":
            return float(data_val) >= float(rule_val)
        elif operator == "lte":
            return float(data_val) <= float(rule_val)
        elif operator == "eq":
            return str(data_val).strip().lower() == str(rule_val).strip().lower()
        elif operator == "between":

            return float(rule_val['min']) <= float(data_val) <= float(rule_val['max'])
        elif operator == "in":

            return str(data_val).strip().lower() in [str(v).strip().lower() for v in rule_val]
        elif operator == "lte_multiplier":

            if not context or rule_val.get('multiplier_field') not in context:
                return False
            base_target = float(context[rule_val['multiplier_field']])
            max_allowed = base_target * float(rule_val['multiplier'])
            return float(data_val) <= max_allowed
    except (ValueError, TypeError, KeyError):
        return False
        
    return False


class RuleEngine:
    def __init__(self, config_path: str = "config/rules.yaml"):
        with open(config_path, "r") as file:
            self.config = yaml.safe_load(file)
        self.gap_rules = self.config.get("gap_rules", [])
        self.eligibility_rules = self.config.get("eligibility_rules", [])

    def run_gap_analysis(self, customer_data: Dict[str, Any]) -> List[Dict[str, Any]]:
        triggered_gaps = []

        for rule in self.gap_rules:
            field = rule["field"]
            val = customer_data.get(field)
            
            if val is None:
                continue

            if evaluate_operator(rule["operator"], val, rule["value"]):
                raw_template = rule.get("action_template",rule.get("action",""))
                rendered_action=raw_template.replace("{current_value}",str(val))
                
                triggered_gaps.append({
                    "id": rule["id"],
                    "field": field,
                    "impact": rule["impact"],
                    "estimated_score_gain": rule["estimated_score_gain"],
                    "action": rendered_action
                })

        severity_weights = {"high": 3, "medium": 2, "low": 1}

        sorted_gaps = sorted(
            triggered_gaps, 
            key=lambda x: (severity_weights.get(x["impact"], 0), x["estimated_score_gain"]), 
            reverse=True
        )
        return sorted_gaps

    def run_eligibility_evaluation(self, customer_data: Dict[str, Any]) -> Dict[str, Any]:
        if not self.eligibility_rules:
            return {"eligible": False, "fail_reasons": ["No eligibility schema defined"], "risk_score": 100}

        policy = self.eligibility_rules[0]
        group_logic = policy.get("logic", "AND")
        sub_rules = policy.get("rules", [])

        fail_reasons = []
        total_weights = 0.0
        failed_weights = 0.0

        for rule in sub_rules:
            field = rule["field"]
            val = customer_data.get(field)
            weight = float(rule.get("weight", 0.0))
            total_weights += weight

            rule_value = rule.get("value")
            if rule["operator"] == "between":
                rule_value = {"min": rule.get("min"), "max": rule.get("max")}
            elif rule["operator"] == "in":
                rule_value = rule.get("values")
            elif rule["operator"] == "lte_multiplier":
                rule_value = {"multiplier_field": rule.get("multiplier_field"), "multiplier": rule.get("multiplier")}

            is_valid = evaluate_operator(rule["operator"], val, rule_value, context=customer_data)

            if not is_valid:
                fail_reasons.append(rule["message"])
                failed_weights += weight

        if group_logic == "AND":
            is_eligible = len(fail_reasons) == 0
        elif group_logic == "OR":
            is_eligible = len(fail_reasons) < len(sub_rules)
            if is_eligible:
                fail_reasons = [] 

        risk_score = 0
        if total_weights > 0:
            risk_score = int((failed_weights / total_weights) * 100)

        return {
            "eligible": is_eligible,
            "fail_reasons": fail_reasons if not is_eligible else [],
            "risk_score": risk_score
        }