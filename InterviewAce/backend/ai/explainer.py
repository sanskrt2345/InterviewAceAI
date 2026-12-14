"""SHAP explanation of the overall score.

It explains our rule-based formula (not a trained model): how far each part
moved the score away from a middle answer that scores 50 on everything.
"""
NAMES = ["relevance", "communication", "quality"]


def explain(score_function, values: list[float]) -> dict | None:
    try:
        import numpy as np
        import shap
    except ImportError:  # the app still works without SHAP
        return None

    def model(rows):
        return np.array([score_function(*row) for row in rows])

    explainer = shap.explainers.Exact(model, np.full((1, len(NAMES)), 50.0))
    result = explainer(np.array([values], dtype=float))
    return {
        "baseline": round(float(result.base_values[0]), 1),
        "contributions": {n: round(float(v), 1) for n, v in zip(NAMES, result.values[0])},
    }
