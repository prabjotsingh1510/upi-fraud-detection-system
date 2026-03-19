import joblib
import os
import pandas as pd
from sklearn.ensemble import IsolationForest

def train_behavioral_model():
    print("Training Behavioral Isolation Forest...")
    # Generate mock behavioral data
    # Normal behavior: typing 2-5, velocity 100-500, clicks 0.5-2, length 10-300, flag 0
    # Fraud behavior: typing >10 (bot), velocity > 1000, clicks > 5, length < 2, flag 1
    
    import numpy as np
    n_normal = 2000
    n_fraud = 100
    
    normal_data = {
        'typing_speed': np.random.uniform(2, 5, n_normal),
        'mouse_velocity': np.random.uniform(100, 500, n_normal),
        'click_frequency': np.random.uniform(0.5, 2, n_normal),
        'session_length': np.random.uniform(10, 300, n_normal),
        'device_change_flag': np.zeros(n_normal)
    }
    
    fraud_data = {
        'typing_speed': np.random.uniform(10, 20, n_fraud),
        'mouse_velocity': np.random.uniform(1000, 2000, n_fraud),
        'click_frequency': np.random.uniform(5, 15, n_fraud),
        'session_length': np.random.uniform(0.1, 2, n_fraud),
        'device_change_flag': np.ones(n_fraud)
    }
    
    df_normal = pd.DataFrame(normal_data)
    df_fraud = pd.DataFrame(fraud_data)
    
    df = pd.concat([df_normal, df_fraud], ignore_index=True)
    
    iso_forest = IsolationForest(contamination=0.05, random_state=42)
    iso_forest.fit(df)
    
    models_dir = 'backend/ml_models'
    if not os.path.exists(models_dir):
        os.makedirs(models_dir)
        
    joblib.dump(iso_forest, os.path.join(models_dir, 'behavioral_iso_forest.pkl'))
    print("Behavioral model saved successfully.")

if __name__ == "__main__":
    train_behavioral_model()
