import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import IsolationForest
from xgboost import XGBClassifier
from sklearn.metrics import classification_report, f1_score, precision_score, recall_score, confusion_matrix
import joblib
import shap
import os
import warnings

warnings.filterwarnings('ignore')

def train_models():
    print("Loading data...")
    df = pd.read_csv('ml/transactions.csv')
    
    features = ['amount', 'transaction_velocity', 'geolocation_consistency', 'vpa_reputation_score']
    target = 'is_fraud'
    
    X = df[features]
    y = df[target]
    
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    print("Training Isolation Forest...")
    iso_forest = IsolationForest(contamination=0.06, random_state=42, n_estimators=100)
    iso_forest.fit(X_train)
    
    X_train['iso_score'] = iso_forest.decision_function(X_train)
    X_test['iso_score'] = iso_forest.decision_function(X_test)
    
    print("Training XGBoost...")
    # Reduced scale_pos_weight
    xgb_model = XGBClassifier(
        n_estimators=200,
        learning_rate=0.05,
        max_depth=6,
        subsample=0.9,
        colsample_bytree=0.9,
        use_label_encoder=False,
        eval_metric='logloss',
        random_state=42
    )
    
    xgb_model.fit(X_train, y_train)
    
    print("Evaluating model...")
    y_pred = xgb_model.predict(X_test)
    
    f1 = f1_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred)
    recall = recall_score(y_test, y_pred)
    
    print(f"F1 Score: {f1:.4f}")
    print(f"Precision: {precision:.4f}")
    print(f"Recall: {recall:.4f}")
    print("\nConfusion Matrix:")
    print(confusion_matrix(y_test, y_pred))
    
    if not os.path.exists('ml/models'):
        os.makedirs('ml/models')
        
    joblib.dump(xgb_model, 'ml/models/xgb_fraud_model.pkl')
    joblib.dump(iso_forest, 'ml/models/iso_forest_model.pkl')
    
    explainer = shap.TreeExplainer(xgb_model)
    joblib.dump(explainer, 'ml/models/shap_explainer.pkl')
    print("Models saved.")

if __name__ == "__main__":
    train_models()
