import re
import random

MOCK_RESPONSES = [
    "Based on my analysis of {tx_id}, the transaction velocity is highly anomalous for this user.",
    "The device footprint indicates a new IP address in a different region, combined with a high transaction amount.",
    "I checked the network graph. This sender is closely linked to a known fraud syndicate node.",
    "The behavioral anomalies detected suggest an automated script rather than a human user.",
    "This looks like an account takeover attempt given the recent activity footprint."
]

def generate_copilot_response(message: str, transaction_id: str = None) -> str:
    msg_lower = message.lower()
    tx_ref = transaction_id if transaction_id else "this transaction"
    
    if "why" in msg_lower or "explain" in msg_lower:
        return f"I flagged {tx_ref} primarily due to abnormal behavioral biometrics and high transaction velocity. Would you like me to break down the specific score contributors?"
    elif "graph" in msg_lower or "network" in msg_lower:
        return f"In the fraud network graph, the sender of {tx_ref} shares a device ID with two other accounts previously marked as fraud."
    elif "action" in msg_lower or "block" in msg_lower or "recommend" in msg_lower:
        return f"I recommend immediately blocking {tx_ref} and placing the sender's account under temporary suspension pending manual review."
    elif "history" in msg_lower:
        return f"This user has a very low historical transaction volume. The current transfer size is more than 50x their normal range."
    elif "hello" in msg_lower or "hi" in msg_lower:
        return "Hello! I'm your AI Fraud Copilot. I can help investigate transactions, explain risk scores, or recommend actions. What do you need help with?"
    else:
        return random.choice(MOCK_RESPONSES).replace("{tx_id}", tx_ref)
