import numpy as np

class EnsemblePredictor:
    def __init__(self, models: dict):
        """
        models should be a dict of name: model_instance
        E.g. {'xgboost': model1, 'random_forest': model2, 'logistic_regression': model3}
        """
        self.models = models
        # Equal weights by default, can be learned later
        self.weights = {name: 1.0 / len(models) for name in models}

    def predict_proba(self, features: np.ndarray) -> dict:
        """
        Returns individual probabilities and the weighted ensemble probability.
        """
        results = {}
        ensemble_prob = 0.0
        
        for name, model in self.models.items():
            if hasattr(model, 'predict_proba'):
                prob = model.predict_proba(features)[0][1] # Probability of class 1 (fraud)
            elif hasattr(model, 'decision_function'):
                # Handle models without predict_proba like some SVMs
                score = model.decision_function(features)[0]
                prob = 1.0 / (1.0 + np.exp(-score)) # Sigmoid
            else:
                prob = 0.5 # Fallback
                
            results[name] = float(prob)
            ensemble_prob += prob * self.weights[name]
            
        results['ensemble_weighted'] = float(ensemble_prob)
        return results
