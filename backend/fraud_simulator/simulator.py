import random
import uuid
import time

CITIES = ["Mumbai", "Delhi", "Bangalore", "Hyderabad", "Pune", "Chennai"]

def generate_velocity_attack(behavior_metrics: dict) -> list[dict]:
    # Same user sending many txns quickly
    attacks = []
    vpa = f"attacker_{random.randint(100,999)}@upi"
    for _ in range(5):
        attacks.append({
            "transaction_id": str(uuid.uuid4()),
            "amount": random.randint(1000, 5000),
            "sender_vpa": vpa,
            "receiver_vpa": f"victim_{random.randint(1000,9999)}@upi",
            "transaction_velocity": 50 + random.randint(0, 50), # Highly anomalous
            "device_id_fingerprint": behavior_metrics.get('deviceFingerprint', 'unknown_device'),
            "geolocation_consistency": 1, 
            "vpa_reputation_score": 10,
            "behavioral_data": behavior_metrics
        })
    return attacks

def generate_location_attack(behavior_metrics: dict) -> list[dict]:
    # Account takeover from new location
    attacks = []
    vpa = f"legit_user_{random.randint(100,999)}@upi"
    for _ in range(2):
        attacks.append({
            "transaction_id": str(uuid.uuid4()),
            "amount": random.randint(20000, 80000), # large drain
            "sender_vpa": vpa,
            "receiver_vpa": "offshore_mule@upi",
            "transaction_velocity": random.randint(1, 5), 
            "device_id_fingerprint": f"new_device_{random.randint(100,999)}",
            "geolocation_consistency": 0, # Location mismatch
            "vpa_reputation_score": 50,
            "behavioral_data": behavior_metrics # Optional: could have high anomaly here too
        })
    return attacks

def generate_fraud_ring(behavior_metrics: dict) -> list[dict]:
    # Multiple devices transferring to same mule network
    attacks = []
    mule_vpa = f"ring_boss_{random.randint(10,99)}@upi"
    shared_device = f"compromised_device_{random.randint(100,999)}"
    
    for _ in range(4):
        attacks.append({
            "transaction_id": str(uuid.uuid4()),
            "amount": random.randint(5000, 15000),
            "sender_vpa": f"stolen_acc_{random.randint(1000,9999)}@upi",
            "receiver_vpa": mule_vpa,
            "transaction_velocity": random.randint(1, 5), 
            "device_id_fingerprint": shared_device, # Same device used for multiple sender VPAs!
            "geolocation_consistency": 1, 
            "vpa_reputation_score": 20,
            "behavioral_data": behavior_metrics 
        })
    return attacks

def generate_attack(mode: str, behavior_metrics: dict) -> list[dict]:
    if mode == "velocity":
        return generate_velocity_attack(behavior_metrics)
    elif mode == "location":
        return generate_location_attack(behavior_metrics)
    elif mode == "ring":
        return generate_fraud_ring(behavior_metrics)
    else:
        # Default generic
        return generate_velocity_attack(behavior_metrics)
