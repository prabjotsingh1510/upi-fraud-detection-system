from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class Transaction(BaseModel):
    transaction_id: str
    amount: float
    sender_vpa: str
    receiver_vpa: str
    timestamp: datetime = Field(default_factory=datetime.now)
    # Features
    transaction_velocity: int
    device_id_fingerprint: str
    geolocation_consistency: int # 1 or 0
    vpa_reputation_score: int # 0-100

class PredictionResponse(BaseModel):
    transaction_id: str
    is_fraud: bool
    fraud_probability: float
    risk_level: str # 'Low', 'Medium', 'High', 'Critical'
    # Explanation
    explanation: Optional[str] = None
    shap_values: Optional[dict] = None
    processing_time_ms: float

class AnalyticsResponse(BaseModel):
    total_transactions: int
    fraud_detected: int
    fraud_rate: float
    recent_frauds: list[dict]
