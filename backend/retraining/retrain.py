import json
from datetime import datetime

class FeedbackManager:
    def __init__(self, redis_client):
        self.redis = redis_client

    def log_feedback(self, transaction_id: str, is_fraud: bool, analyst_id: str = "auto_analyst"):
        """Stores human-in-the-loop feedback for future model retraining"""
        
        feedback_entry = {
            "transaction_id": transaction_id,
            "analyst_id": analyst_id,
            "actual_is_fraud": is_fraud,
            "timestamp": datetime.now().isoformat()
        }
        
        if self.redis:
            self.redis.lpush("training_feedback", json.dumps(feedback_entry))
            self.redis.incr("stats:feedback_collected")
            
        print(f"Feedback logged: {transaction_id} marked as {'FRAUD' if is_fraud else 'CLEAR'}")
        
        # Trigger retraining pipeline check (mock)
        self.check_retraining_threshold()
        
        return feedback_entry
        
    def check_retraining_threshold(self):
        """Mock check - if we got enough feedback, we trigger a retrain job"""
        if self.redis:
            count = int(self.redis.get("stats:feedback_collected") or 0)
            if count > 0 and count % 5 == 0:
                print(f"[RETRAIN] Threshold reached ({count} labeled samples). Triggering model retrain in background...")
                # In real life, trigger Airflow/Kubeflow pipeline here
