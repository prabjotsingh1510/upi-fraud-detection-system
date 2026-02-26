import pandas as pd
import numpy as np
import random
from faker import Faker
from datetime import datetime, timedelta

fake = Faker()
np.random.seed(42)
random.seed(42)

def generate_synthetic_data(num_samples=20000):
    data = []
    
    for _ in range(num_samples):
        # Transaction details
        transaction_id = fake.uuid4()
        timestamp = fake.date_time_between(start_date='-30d', end_date='now')
        
        # Base stats
        is_fraud = 0
        
        # Scenario 1: High Value + Impossible Travel (Clear Fraud)
        if random.random() < 0.03:
            amount = round(random.uniform(50000, 200000), 2)
            transaction_velocity = np.random.randint(1, 10)
            geolocation_consistency = 0 # Inconsistent
            vpa_reputation_score = np.random.randint(0, 60)
            is_fraud = 1
        
        # Scenario 2: High Velocity Attack (Clear Fraud)
        elif random.random() < 0.03:
            amount = round(random.uniform(100, 5000), 2)
            transaction_velocity = np.random.randint(10, 30) # Very high
            geolocation_consistency = 1
            vpa_reputation_score = np.random.randint(0, 40)
            is_fraud = 1
            
        # Scenario 3: Normal transactions
        else:
            amount = round(random.uniform(10, 20000), 2)
            transaction_velocity = np.random.randint(0, 4)
            geolocation_consistency = 1 # Consistent
            vpa_reputation_score = np.random.randint(70, 100)
            is_fraud = 0
            
            # Add some noise (False Positives candidates)
            if random.random() < 0.05:
                amount = round(random.uniform(20000, 80000), 2)
            if random.random() < 0.05:
                transaction_velocity = np.random.randint(5, 8)
        
        # Shared fields
        sender_vpa = fake.email()
        receiver_vpa = fake.email()
        device_id_fingerprint = fake.sha256()[:16]
        
        data.append({
            'transaction_id': transaction_id,
            'timestamp': timestamp,
            'amount': amount,
            'sender_vpa': sender_vpa,
            'receiver_vpa': receiver_vpa,
            'transaction_velocity': transaction_velocity,
            'device_id_fingerprint': device_id_fingerprint,
            'geolocation_consistency': geolocation_consistency,
            'vpa_reputation_score': vpa_reputation_score,
            'is_fraud': is_fraud
        })
        
    df = pd.DataFrame(data)
    return df

if __name__ == "__main__":
    print("Generating synthetic data (Sharper Logic)...")
    df = generate_synthetic_data(num_samples=20000)
    df.to_csv('ml/transactions.csv', index=False)
    print(f"Data generated: {len(df)} records saved to ml/transactions.csv")
    print(df['is_fraud'].value_counts())
