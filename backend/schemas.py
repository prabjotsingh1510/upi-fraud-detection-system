from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class BehavioralData(BaseModel):
    typing_speed: float  # keystrokes per second
    mouse_velocity: float # pixels per second
    click_frequency: float # clicks per second
    session_length: float # seconds
    device_change_flag: int # 1 or 0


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
    behavioral_data: Optional[BehavioralData] = None

class PredictionResponse(BaseModel):
    transaction_id: str
    is_fraud: bool
    fraud_probability: float
    risk_level: str # 'Low', 'Medium', 'High', 'Critical'
    # Explanation
    explanation: Optional[str] = None
    shap_values: Optional[dict] = None
    processing_time_ms: float
    behavior_anomaly_score: Optional[float] = None
    graph_risk_score: Optional[float] = None
    final_risk_score: Optional[float] = None

class AnalyticsResponse(BaseModel):
    total_transactions: int
    fraud_detected: int
    fraud_rate: float
    recent_frauds: list[dict]
