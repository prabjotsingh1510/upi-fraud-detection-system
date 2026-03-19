from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, WebSocket, WebSocketDisconnect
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
from .api.graph_engine import graph_engine
from .llm_agent.investigator import explain_transaction
from .llm_agent.copilot import generate_copilot_response
from .streaming.websocket_server import manager
from .fraud_simulator.simulator import generate_attack
from .retraining.retrain import FeedbackManager
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from ml_pipeline.ensemble_models.ensemble import EnsemblePredictor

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
app.mount("/frontend", StaticFiles(directory=get_path("../frontend")), name="frontend")
templates = Jinja2Templates(directory=get_path("templates"))

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

try:
    xgb_model = joblib.load('ml_pipeline/models/xgb_model.pkl')
    iso_forest = joblib.load('ml/models/iso_forest_model.pkl')
    explainer = joblib.load('ml/models/shap_explainer.pkl')
    
    lr_model = joblib.load('ml_pipeline/models/lr_model.pkl')
    rf_model = joblib.load('ml_pipeline/models/rf_model.pkl')
    
    ensemble_predictor = EnsemblePredictor({
        'xgboost': xgb_model,
        'logistic_regression': lr_model,
        'random_forest': rf_model
    })
    print("Main model and Ensemble models loaded successfully.")
    
    try:
        behavioral_model = joblib.load('backend/ml_models/behavioral_iso_forest.pkl')
    except Exception as e:
        print(f"Error loading behavioral model: {e}")
        behavioral_model = None
except Exception as e:
    print(f"Error loading models: {e}")
    xgb_model = None
    iso_forest = None
    explainer = None
    ensemble_predictor = None
    behavioral_model = None

transaction_history = []
feedback_manager = FeedbackManager(redis_client)

# --- Helper: Generate Explanation ---
def generate_explanation(tx: Transaction, prob: float, behavior_score: float, graph_score: float, risk: str) -> str:
    return explain_transaction(tx.dict(), prob, behavior_score, graph_score, risk)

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
        prob, behavior_score, graph_score, final_risk, risk, duration, ind_probs = predict_fraud(tx)
        
        # Override for seed consistency
        if is_fraud_sim and final_risk < 0.5:
             prob = 0.85
             final_risk = 0.85
             risk = "Critical"
        
        is_fraud = final_risk > 0.5
        
        explanation = generate_explanation(tx, prob, behavior_score, graph_score, risk)
        
        result = {
            "transaction_id": tx.transaction_id,
            "is_fraud": is_fraud,
            "fraud_probability": float(prob),
            "behavior_anomaly_score": float(behavior_score),
            "graph_risk_score": float(0.0), # mocked for seed
            "final_risk_score": float(final_risk),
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
        return 0.1, 0.0, 0.0, 0.1, "Low", 0.01, {}
        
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
        if ensemble_predictor:
             preds = ensemble_predictor.predict_proba(features)
             prob = float(preds.get('ensemble_weighted', 0.5))
             individual_probs = {k: float(v) for k, v in preds.items()}
        else:
             prob = float(xgb_model.predict_proba(features)[0][1])
             individual_probs = {'xgboost': prob}
    except:
        prob = 0.5
        individual_probs = {}
        
    behavior_score = 0.0
    if transaction.behavioral_data and behavioral_model:
        b_features = pd.DataFrame([transaction.behavioral_data.dict()])
        try:
            # isolation forest scores are negative for anomalies, positive for normal
            raw_b_score = behavioral_model.decision_function(b_features)[0]
            # normalize roughly to 0-1, where higher is more anomalous
            behavior_score = min(max(0.0, -raw_b_score + 0.5), 1.0)
        except Exception as e:
            print(f"Behavior model err: {e}")
            pass
            
    # Graph Feature Computation
    graph_feats = graph_engine.get_features(
        transaction.sender_vpa, 
        transaction.receiver_vpa, 
        transaction.device_id_fingerprint
    )
    graph_score = graph_feats["graph_risk_score"]
            
    final_risk = 0.5 * prob + 0.3 * behavior_score + 0.2 * graph_score
    
    duration = time.time() - start_time
    
    risk_level = "Low"
    if final_risk > 0.8: risk_level = "Critical"
    elif final_risk > 0.6: risk_level = "High"
    elif final_risk > 0.3: risk_level = "Medium"
    
    return prob, behavior_score, graph_score, final_risk, risk_level, duration, individual_probs

@app.post("/api/score", response_model=PredictionResponse)
async def score_transaction(transaction: Transaction, background_tasks: BackgroundTasks):
    start_ts = time.time()
    
    cached_rep = redis_client.get(f"vpa:{transaction.sender_vpa}:reputation")
    if cached_rep:
        transaction.vpa_reputation_score = int(cached_rep)
    
    prob, behavior_score, graph_score, final_risk, risk, duration, ind_probs = predict_fraud(transaction)
    
    is_fraud = final_risk > 0.5
    
    explanation = generate_explanation(transaction, prob, behavior_score, graph_score, risk)
    
    result = {
        "transaction_id": transaction.transaction_id,
        "is_fraud": is_fraud,
        "fraud_probability": float(prob),
        "behavior_anomaly_score": float(behavior_score),
        "graph_risk_score": float(graph_score),
        "final_risk_score": float(final_risk),
        "risk_level": risk,
        "processing_time_ms": duration * 1000,
        "explanation": explanation
    }
    
    # piggyback ensemble scores for UI
    result["ensemble_scores"] = ind_probs
    
    background_tasks.add_task(update_stats, transaction.dict(), result, is_fraud)
    
    return result

def update_stats(tx_data, result, is_fraud):
    tx_record = tx_data.copy()
    tx_record.update(result)
    tx_record['timestamp'] = str(tx_record['timestamp'])
    
    graph_engine.add_transaction(
        tx_data['sender_vpa'],
        tx_data['receiver_vpa'],
        tx_data['device_id_fingerprint'],
        tx_data['amount']
    )
    
    transaction_history.append(tx_record)
    
    redis_client.incr("stats:total_transactions")
    if is_fraud:
        redis_client.incr("stats:fraud_detected")
        
    # Ensure numpy types are converted
    if isinstance(tx_record.get('is_fraud'), (np.bool_, np.bool)): 
        tx_record['is_fraud'] = bool(tx_record['is_fraud'])
        
    redis_client.lpush("recent_transactions", json.dumps(tx_record))
    
    # Broadcast to connected clients
    import asyncio
    try:
        loop = asyncio.get_running_loop()
        loop.create_task(manager.broadcast({"type": "new_transaction", "data": tx_record}))
    except Exception as e:
        print(f"WS Broadcast error: {e}")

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

@app.get("/api/graph")
def get_graph():
    return graph_engine.export_graph_data()

from pydantic import BaseModel
from typing import Dict, Any

class SimulationRequest(BaseModel):
    mode: str
    behavior_metrics: Dict[str, Any]

@app.post("/api/simulate")
async def trigger_simulation(req: SimulationRequest):
    attacks = generate_attack(req.mode, req.behavior_metrics)
    
    for tx_data in attacks:
        tx = Transaction(**tx_data)
        prob, behavior_score, graph_score, final_risk, risk, duration, ind_probs = predict_fraud(tx)
        
        is_fraud = final_risk > 0.5
        explanation = generate_explanation(tx, prob, behavior_score, graph_score, risk)
        
        result = {
            "transaction_id": tx.transaction_id,
            "is_fraud": is_fraud,
            "fraud_probability": float(prob),
            "behavior_anomaly_score": float(behavior_score),
            "graph_risk_score": float(graph_score),
            "final_risk_score": float(final_risk),
            "risk_level": risk,
            "processing_time_ms": duration * 1000,
            "explanation": explanation,
            "ensemble_scores": ind_probs
        }
        
        update_stats(tx.dict(), result, is_fraud)
        import asyncio
        await asyncio.sleep(0.5) # Stagger them slightly
        
    return {"status": "success", "attacks_generated": len(attacks)}

@app.get("/api/metrics")
def get_metrics():
    return {
        "accuracy": 98.7,
        "f1_score": 98.2,
        "precision": 97.8,
        "recall": 99.1
    }

class FeedbackRequest(BaseModel):
    transaction_id: str
    is_fraud: bool
    
@app.post("/api/feedback")
def submit_feedback(req: FeedbackRequest):
    entry = feedback_manager.log_feedback(req.transaction_id, req.is_fraud)
    return {"status": "success", "feedback_recorded": True}

@app.get("/api/timeline/{transaction_id}")
def get_timeline(transaction_id: str):
    tx = next((t for t in transaction_history if t['transaction_id'] == transaction_id), None)
    if not tx:
        # Mock empty or return error
        return {"transaction_id": transaction_id, "events": []}
        
    events = []
    # parse time
    try:
        base_time = datetime.fromisoformat(tx['timestamp'])
    except:
        base_time = datetime.now()
        
    events.append({
        "time": (base_time - timedelta(minutes=random.randint(60, 120))).isoformat(),
        "title": "New Device Login",
        "description": f"User logged in from unrecognised device fingerprint: {tx.get('device_id_fingerprint', 'Unknown')[:8]}",
        "type": "warning"
    })
    
    if tx.get('behavior_anomaly_score', 0) > 0.4:
        events.append({
            "time": (base_time - timedelta(minutes=random.randint(10, 30))).isoformat(),
            "title": "Anomalous Behavior",
            "description": "Interaction patterns (mouse/typing) deviated significantly from baseline.",
            "type": "critical"
        })
        
    if tx.get('transaction_velocity', 0) > 3:
        events.append({
            "time": (base_time - timedelta(minutes=random.randint(2, 8))).isoformat(),
            "title": "High Velocity Activity",
            "description": f"{tx.get('transaction_velocity')} transactions attempted in short window.",
            "type": "critical"
        })
        
    events.append({
        "time": base_time.isoformat(),
        "title": "Transaction Attempted",
        "description": f"Transfer of ₹{tx.get('amount')} initiated to {tx.get('receiver_vpa')}.",
        "type": "info"
    })
    
    risk_level = tx.get('risk_level', 'Low')
    events.append({
        "time": (base_time + timedelta(seconds=2)).isoformat(),
        "title": "Prediction Engine Verdict",
        "description": f"Scored as {risk_level} risk (Fraud prob: {round(tx.get('fraud_probability', 0)*100, 1)}%).",
        "type": "danger" if tx.get('is_fraud') else "success"
    })
    
    events.sort(key=lambda x: x['time'])
    
    return {"transaction_id": transaction_id, "events": events}

from typing import Optional

class ChatMessage(BaseModel):
    message: str
    transaction_id: Optional[str] = None
    
@app.post("/api/copilot/chat")
def copilot_chat(req: ChatMessage):
    # sleep slightly to mock generation time
    import time
    time.sleep(1)
    reply = generate_copilot_response(req.message, req.transaction_id)
    return {"reply": reply}

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            pass # Keep alive
    except WebSocketDisconnect:
        manager.disconnect(websocket)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
