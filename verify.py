import requests
import time
import json

BASE_URL = "http://localhost:8000"

def verify_system():
    print("Verifying System...")
    
    # 1. Check Root (Dashboard HTML)
    try:
        res = requests.get(f"{BASE_URL}/")
        if res.status_code == 200 and "<html" in res.text:
            print("PASS: Dashboard HTML loaded")
        else:
            print(f"FAIL: Dashboard HTML check. Status: {res.status_code}")
    except Exception as e:
        print(f"FAIL: Connection Error: {e}")
        return

    # 2. Check Score Endpoint (Normal)
    tx_normal = {
        "transaction_id": "test_normal_1",
        "amount": 500.0,
        "sender_vpa": "alice@upi",
        "receiver_vpa": "bob@upi",
        "transaction_velocity": 2,
        "device_id_fingerprint": "dev123",
        "vpa_reputation_score": 90,
        "geolocation_consistency": 1
    }
    
    res = requests.post(f"{BASE_URL}/api/score", json=tx_normal)
    print(f"Normal TX Response: {res.status_code}")
    data = res.json()
    print(f"Risk: {data['risk_level']}, Prob: {data['fraud_probability']}")
    if 'explanation' in data and data['explanation']:
        print(f"Explanation: {data['explanation']}")
    else:
        print("WARN: No explanation provided?")
        
    if data['risk_level'] == 'Low':
        print("PASS: Normal transaction correctly classified as Low Risk")
    else:
        print("WARN: Normal transaction flagged?")

    # 3. Check Score Endpoint (Fraud)
    tx_fraud = {
        "transaction_id": "test_fraud_1",
        "amount": 100000.0,
        "sender_vpa": "hacker@upi",
        "receiver_vpa": "victim@upi",
        "transaction_velocity": 20,
        "device_id_fingerprint": "bad_dev",
        "vpa_reputation_score": 10,
        "geolocation_consistency": 0
    }
    
    res = requests.post(f"{BASE_URL}/api/score", json=tx_fraud)
    print(f"Fraud TX Response: {res.status_code}")
    data = res.json()
    print(f"Risk: {data['risk_level']}, Prob: {data['fraud_probability']}")
    if data['risk_level'] in ['High', 'Critical']:
        print("PASS: Fraud transaction correctly classified as High/Critical Risk")
    else:
        print("FAIL: Fraud transaction missed!")

    # 4. Check Analytics
    res = requests.get(f"{BASE_URL}/api/analytics")
    print(f"Analytics Response: {res.status_code}")
    data = res.json()
    print(f"Total TX: {data['total_transactions']}, Fraud Detected: {data['fraud_detected']}")
    if data['total_transactions'] >= 2:
        print("PASS: Analytics updated correctly")
    else:
        print("FAIL: Analytics not updating")

if __name__ == "__main__":
    time.sleep(2) # Give server time to start
    verify_system()
