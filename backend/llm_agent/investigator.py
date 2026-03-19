import time
import random

def explain_transaction(tx_data: dict, prob: float, behavior_score: float, graph_score: float, risk: str) -> str:
    """
    Mock LLM agent that generates a structured investigation report.
    Returns HTML formatted text for the dashboard.
    """
    factors = []
    
    if tx_data.get('geolocation_consistency') == 0:
        factors.append("<li><span class='text-rose-400'>Location mismatch</span> (Impossible travel distance detected).</li>")
        
    if tx_data.get('transaction_velocity', 0) > 10:
        factors.append(f"<li><span class='text-amber-400'>High transaction velocity</span> ({tx_data.get('transaction_velocity')} tx/hr exceeds normal baseline).</li>")
        
    if tx_data.get('amount', 0) > 50000:
        factors.append(f"<li><span class='text-amber-400'>High value transfer</span> (₹{tx_data.get('amount')} is unusually high for this account).</li>")
        
    if behavior_score > 0.6:
        factors.append("<li><span class='text-rose-400'>Bot-like behavior</span> detected (highly anomalous typing/clicking speed).</li>")
        
    if graph_score > 0.4:
        factors.append("<li><span class='text-rose-400'>Suspicious network linkages</span> (device shared across multiple flagged accounts).</li>")
        
    if not factors:
        if risk == "Low":
            return """
            <div class="space-y-2 text-sm">
                <p><strong>Status:</strong> Clear</p>
                <p>Transaction aligns perfectly with the user's historical baseline. No significant risk indicators found.</p>
                <p class="text-emerald-400 font-medium pt-2">Recommendation: Proceed normally.</p>
            </div>
            """
        else:
            factors.append("<li>Complex pattern anomaly detected by ensemble models.</li>")

    factors_html = "".join(factors)
    
    reclasstext = "text-rose-400" if risk in ["High", "Critical"] else "text-amber-400"
    rec = "Flag for manual review and temporary freeze." if risk in ["High", "Critical"] else "Monitor for further activity."
            
    report = f"""
    <div class="space-y-3 text-sm">
        <p class="text-slate-300 border-b border-light pb-2"><strong>Fraud Investigation Report</strong></p>
        <div class="pl-2">
            <p class="text-xs text-slate-500 mb-1">Key Risk Indicators:</p>
            <ul class="list-disc pl-4 space-y-1">
                {factors_html}
            </ul>
        </div>
        <div class="mt-3 pt-2 border-t border-light">
            <p class="font-medium {reclasstext}">Recommendation: {rec}</p>
        </div>
    </div>
    """
    return report

