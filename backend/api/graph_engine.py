import networkx as nx

class GraphFraudEngine:
    def __init__(self):
        self.G = nx.Graph()
    
    def add_transaction(self, sender, receiver, device, amount):
        # Nodes
        self.G.add_node(sender, type='user')
        self.G.add_node(receiver, type='merchant')
        self.G.add_node(device, type='device')
        
        # Edges
        self.G.add_edge(sender, receiver, amount=amount)
        self.G.add_edge(sender, device)
        
    def get_features(self, sender, receiver, device):
        # Compute local features efficiently 
        # (avoiding full graph centrality which is O(V^3) on every request)
        
        # Degree Centrality (local degree)
        sender_degree = self.G.degree(sender) if self.G.has_node(sender) else 0
        device_degree = self.G.degree(device) if self.G.has_node(device) else 0
        
        # Simple graph anomaly heuristics:
        # e.g. a device linked to many sender nodes
        device_linked_senders = 0
        if self.G.has_node(device):
            # count neighbors of device that are type user
            device_linked_senders = sum(1 for neighbor in self.G.neighbors(device) if self.G.nodes[neighbor].get('type') == 'user')
        
        # e.g. a merchant receiving from many users
        merchant_linked_senders = 0
        if self.G.has_node(receiver):
            merchant_linked_senders = sum(1 for neighbor in self.G.neighbors(receiver) if self.G.nodes[neighbor].get('type') == 'user')
            
        # compute a raw risk score: if a device is shared among 3+ users -> HIGH risk
        graph_risk_score = 0.0
        if device_linked_senders > 2:
            graph_risk_score += 0.5
        if merchant_linked_senders > 5:
            graph_risk_score += 0.3
            
        return {
            "sender_degree": sender_degree,
            "device_shared_count": device_linked_senders,
            "merchant_degree": merchant_linked_senders,
            "graph_risk_score": min(1.0, graph_risk_score)
        }
    
    def export_graph_data(self):
        # Limit to recent nodes for visualizaton
        nodes = []
        edges = []
        
        node_limit = 200
        count = 0
        
        for n, d in self.G.nodes(data=True):
            if count > node_limit: break
            nodes.append({"id": n, "group": 1 if d.get('type') == 'user' else 2 if d.get('type') == 'merchant' else 3})
            count += 1
            
        edge_limit = 300
        count = 0
        for u, v, d in self.G.edges(data=True):
            if count > edge_limit: break
            edges.append({"source": u, "target": v, "value": 1})
            count += 1
            
        return {"nodes": nodes, "links": edges}

# Global singleton
graph_engine = GraphFraudEngine()
