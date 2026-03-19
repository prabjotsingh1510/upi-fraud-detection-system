import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
import xgboost as xgb
import joblib
import os

def create_mock_data(n_samples=5000):
    np.random.seed(42)
    # create synthetic fraud data
    amount = np.random.exponential(scale=5000, size=n_samples)
    velocity = np.random.poisson(lam=2, size=n_samples)
    device_risk = np.random.uniform(0, 1, size=n_samples)
    
    # Simple rule for fraud: High amount + high velocity + high device risk
    fraud_prob = (amount / 20000) * 0.4 + (velocity / 10) * 0.4 + device_risk * 0.2
    y = (fraud_prob + np.random.normal(0, 0.1, n_samples) > 0.6).astype(int)
    
    # Imbalance
    y[np.random.choice(n_samples, int(n_samples*0.9), replace=False)] = 0
    
    X = pd.DataFrame({
        'amount': amount,
        'transaction_velocity': velocity,
        'device_id_fingerprint': device_risk,
        'geolocation_consistency': np.random.uniform(0, 1, n_samples),
        'vpa_reputation_score': np.random.randint(1, 100, n_samples)
    })
    return X, y

def train_ensemble():
    print("Generating training data...")
    X, y = create_mock_data()
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    print("Training Logistic Regression...")
    lr_model = LogisticRegression(class_weight='balanced')
    lr_model.fit(X_train, y_train)
    
    print("Training Random Forest...")
    rf_model = RandomForestClassifier(n_estimators=50, class_weight='balanced', random_state=42)
    rf_model.fit(X_train, y_train)
    
    print("Training XGBoost...")
    xgb_model = xgb.XGBClassifier(n_estimators=50, scale_pos_weight=10, random_state=42)
    xgb_model.fit(X_train, y_train)
    
    # Save models
    os.makedirs('ml_pipeline/models', exist_ok=True)
    joblib.dump(lr_model, 'ml_pipeline/models/lr_model.pkl')
    joblib.dump(rf_model, 'ml_pipeline/models/rf_model.pkl')
    joblib.dump(xgb_model, 'ml_pipeline/models/xgb_model.pkl')
    
    print("Ensemble Models trained and saved successfully.")

if __name__ == '__main__':
    train_ensemble()
