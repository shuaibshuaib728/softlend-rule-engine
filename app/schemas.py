from pydantic import BaseModel, Field, field_validator
from typing import Optional, Literal, List

class CustomerDataPayload(BaseModel):
    customer_id: str = Field(..., description="Unique alphanumeric customer ID identifier")
    
    credit_utilisation_pct: Optional[float] = Field(0.0, ge=0, le=100)
    missed_payments_12m: Optional[int] = Field(0, ge=0)
    written_off_accounts: Optional[int] = Field(0, ge=0)
    credit_age_months: Optional[int] = Field(0, ge=0)
    hard_enquiries_6m: Optional[int] = Field(0, ge=0)
    
    age: Optional[int] = Field(None, ge=0, le=120)
    cibil_score: Optional[int] = Field(None, ge=300, le=900)
    monthly_income: Optional[float] = Field(0.0, ge=0)
    existing_emis: Optional[float] = Field(0.0, ge=0)
    requested_amount: Optional[float] = Field(0.0, ge=0)
    employment_type: Optional[str] = Field("unknown")

    @property
    def foir(self) -> float:
        if not self.monthly_income or self.monthly_income <= 0:
            return 0.0
        return round(self.existing_emis / self.monthly_income, 4)

    def to_dict_with_derived_metrics(self) -> dict:
        base_dict = self.model_dump()
        base_dict["foir"] = self.foir  
        return base_dict

class APIAnalyseRequest(BaseModel):
    mode: Literal["gap_analysis", "eligibility"] = Field(..., description="The structural engine execution track mode selection")
    payload: CustomerDataPayload = Field(..., description="The complete payload mapping containing customer financial details")