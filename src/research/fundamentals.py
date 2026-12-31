"""Filing-first fundamentals schema. Vendor ratios are hints, never evidence."""
from dataclasses import dataclass, field
@dataclass
class FilingFundamentals:
    symbol:str; period_end:str; source_url:str; retrieved_at:str
    revenue:float|None=None; eps:float|None=None; operating_cash_flow:float|None=None
    net_income:float|None=None; total_debt:float|None=None; equity:float|None=None
    book_value_per_share:float|None=None; dividend_per_share:float|None=None
    shares_outstanding:float|None=None; sector_metrics:dict=field(default_factory=dict)
    notes:str=""
    def completeness(self):
        core=[self.revenue,self.eps,self.operating_cash_flow,self.equity,self.shares_outstanding]
        return sum(v is not None for v in core)/len(core)
SECTOR_TEMPLATES={
 "bank":["capital_adequacy_ratio","npl_ratio","cost_to_income","loan_growth","deposit_growth"],
 "insurance":["gross_written_premium","claims_ratio","combined_ratio","solvency_ratio","investment_income"],
 "consumer":["gross_margin","volume_growth","input_cost_pressure","working_capital_days"],
 "cement":["capacity_utilisation","energy_cost_per_tonne","price_per_tonne","capex"],
 "telecom":["arpu","subscriber_growth","capex_intensity","fx_debt"],
 "energy":["production","realised_price","lifting_cost","reserves","fx_exposure"],
}
