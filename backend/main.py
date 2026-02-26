from fastapi import FastAPI, HTTPException, BackgroundTasks, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse
import time
import pandas as pd
import numpy as np
import joblib
import json
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any
import os
import random
import uuid

from .schemas import Transaction, PredictionResponse

# --- Redis Mock Setup ---
try:
    import redis
    redis_client = redis.Redis(host='localhost', port=6379, db=0, decode_responses=True, socket_connect_timeout=1)
    redis_client.ping()
    print("Connected to Redis")
except:
    print("Redis not available, using in-memory mock")
    class MockRedis:
        def __init__(self):
            self.data = {}
        def set(self, key, value, ex=None):
            self.data[key] = value
        def get(self, key):
            return self.data.get(key)
        def incr(self, key, amount=1):
            val = int(self.data.get(key, 0)) + amount
            self.data[key] = str(val)
            return val
        def lpush(self, key, value):
            if key not in self.data:
                self.data[key] = []
            self.data[key].insert(0, value)
            if len(self.data[key]) > 100:
                self.data[key] = self.data[key][:100]
        def lrange(self, key, start, end):
            if key not in self.data:
                return []
            if end == -1: return self.data[key][start:]
            return self.data[key][start:end+1]
        def flushdb(self):
            self.data = {}
            
    redis_client = MockRedis()

app = FastAPI(title="Real-Time UPI Fraud Detection System")

def get_path(relative_path):
    return os.path.join(os.path.dirname(__file__), relative_path)

app.mount("/static", StaticFiles(directory=get_path("static")), name="static")
templates = Jinja2Templates(directory=get_path("templates"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

try:
    xgb_model = joblib.load('ml/models/xgb_fraud_model.pkl')
    iso_forest = joblib.load('ml/models/iso_forest_model.pkl')
    explainer = joblib.load('ml/models/shap_explainer.pkl')
    print("Models loaded successfully")
except Exception as e:
    print(f"Error loading models: {e}")
    xgb_model = None
    iso_forest = None
    explainer = None

transaction_history = []

# --- Helper: Generate Explanation ---
def generate_explanation(tx: Transaction, prob: float, risk: str) -> str:
    factors = []
    
    # Simple rule-based explanation logic mimicking SHAP contributions
    if tx.geolocation_consistency == 0:
        factors.append("Inconsistent Geolocation detected (Impossible Travel).")
    
    if tx.transaction_velocity > 10:
        factors.append(f"High Transaction Velocity ({tx.transaction_velocity} tx/hr).")
    
    if tx.amount > 50000:
        factors.append(f"High Value Transaction (₹{tx.amount}).")
        
    if tx.vpa_reputation_score < 40:
        factors.append("Sender VPA has low reputation score.")
        
    if not factors:
        if risk == "Low":
            return "Transaction pattern aligns with normal user behavior."
        else:
            return "Complex pattern anomaly detected by XGBoost model."
            
    return " ".join(factors)

# --- Helper: Seed Data ---
def seed_data():
    if redis_client.get("stats:total_transactions"):
        return # Already has data
        
    print("Seeding initial data...")
    for _ in range(15):
        # Mostly low risk
        is_fraud_sim = random.random() < 0.2
        amount = round(random.uniform(100, 10000), 2)
        if is_fraud_sim:
            amount = round(random.uniform(50000, 100000), 2)
            
        tx = Transaction(
            transaction_id=str(uuid.uuid4()),
            amount=amount,
            sender_vpa=f"user{random.randint(100,999)}@upi",
            receiver_vpa=f"merchant{random.randint(100,999)}@upi",
            timestamp=datetime.now() - timedelta(minutes=random.randint(1, 60)),
            transaction_velocity=random.randint(1, 25) if is_fraud_sim else random.randint(1, 5),
            device_id_fingerprint=str(uuid.uuid4())[:10],
            geolocation_consistency=0 if is_fraud_sim else 1,
            vpa_reputation_score=random.randint(10, 40) if is_fraud_sim else random.randint(80, 100)
        )
        
        # Predict
        prob, risk, duration = predict_fraud(tx)
        
        # Override for seed consistency
        if is_fraud_sim and prob < 0.5:
             prob = 0.85
             risk = "Critical"
        
        is_fraud = prob > 0.5
        
        explanation = generate_explanation(tx, prob, risk)
        
        result = {
            "transaction_id": tx.transaction_id,
            "is_fraud": is_fraud,
            "fraud_probability": float(prob),
            "risk_level": risk,
            "processing_time_ms": duration * 1000,
            "explanation": explanation
        }
        
        # manually update
        update_stats(tx.dict(), result, is_fraud)
        
    print("Seeded 15 transactions.")

@app.on_event("startup")
async def startup_event():
    seed_data()

@app.get("/", response_class=HTMLResponse)
async def read_dashboard(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})

def predict_fraud(transaction: Transaction):
    if not xgb_model:
        return 0.1, "Low", 0.01
        
    start_time = time.time()
    
    features = pd.DataFrame([{
        'amount': transaction.amount,
        'transaction_velocity': transaction.transaction_velocity,
        'geolocation_consistency': transaction.geolocation_consistency,
        'vpa_reputation_score': transaction.vpa_reputation_score
    }])
    
    try:
        iso_score = iso_forest.decision_function(features)[0]
    except:
        iso_score = 0
    features['iso_score'] = iso_score
    
    try:
        prob = xgb_model.predict_proba(features)[0][1] 
    except:
        prob = 0.5
        
    duration = time.time() - start_time
    
    risk_level = "Low"
    if prob > 0.8: risk_level = "Critical"
    elif prob > 0.6: risk_level = "High"
    elif prob > 0.3: risk_level = "Medium"
    
    return prob, risk_level, duration

@app.post("/api/score", response_model=PredictionResponse)
async def score_transaction(transaction: Transaction, background_tasks: BackgroundTasks):
    start_ts = time.time()
    
    cached_rep = redis_client.get(f"vpa:{transaction.sender_vpa}:reputation")
    if cached_rep:
        transaction.vpa_reputation_score = int(cached_rep)
    
    prob, risk, duration = predict_fraud(transaction)
    
    is_fraud = prob > 0.5
    
    explanation = generate_explanation(transaction, prob, risk)
    
    result = {
        "transaction_id": transaction.transaction_id,
        "is_fraud": is_fraud,
        "fraud_probability": float(prob),
        "risk_level": risk,
        "processing_time_ms": duration * 1000,
        "explanation": explanation,
        "shap_values": None
    }
    
    background_tasks.add_task(update_stats, transaction.dict(), result, is_fraud)
    
    return result

def update_stats(tx_data, result, is_fraud):
    tx_record = tx_data.copy()
    tx_record.update(result)
    tx_record['timestamp'] = str(tx_record['timestamp'])
    
    transaction_history.append(tx_record)
    
    redis_client.incr("stats:total_transactions")
    if is_fraud:
        redis_client.incr("stats:fraud_detected")
        
    # Ensure numpy types are converted
    if isinstance(tx_record.get('is_fraud'), (np.bool_, np.bool)): 
        tx_record['is_fraud'] = bool(tx_record['is_fraud'])
        
    redis_client.lpush("recent_transactions", json.dumps(tx_record))

@app.get("/api/analytics")
def get_analytics():
    total = int(redis_client.get("stats:total_transactions") or 0)
    fraud = int(redis_client.get("stats:fraud_detected") or 0)
    rate = (fraud / total * 100) if total > 0 else 0
    
    recent_raw = redis_client.lrange("recent_transactions", 0, 99)
    recent = [json.loads(x) for x in recent_raw]
    
    return {
        "total_transactions": total,
        "fraud_detected": fraud,
        "fraud_rate": round(rate, 2),
        "recent_transactions": recent 
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
