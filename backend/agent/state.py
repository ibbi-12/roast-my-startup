from typing import TypedDict, Literal


class RoastState(TypedDict):
    pitch: str
    severity: Literal["gentle", "medium", "brutal"]
    parsed_pitch: dict        # {idea, market, revenue_model, target_user, bold_claims}
    vc_roast: str
    cto_roast: str
    customer_roast: str
    competitor_roast: str
    competitor_data: str      # raw Tavily search results
    rebuttals: list[dict]     # [{agent, target, rebuttal}]
    investment_memo: str
    final_score: float
