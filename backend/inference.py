import pandas as pd
import numpy as np
import joblib
import shap
import os

# Load models on module start
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "models")

print("Loading models into memory...")
try:
    proxy_clf = joblib.load(os.path.join(MODELS_DIR, "clustering_proxy.pkl"))
    gbc = joblib.load(os.path.join(MODELS_DIR, "carbon_gbc.pkl"))
    shap_background = joblib.load(os.path.join(MODELS_DIR, "shap_background.pkl"))
    fuzzy_feature_cols = joblib.load(os.path.join(MODELS_DIR, "fuzzy_feature_cols.pkl"))
    
    explainer = shap.Explainer(gbc.predict_proba, shap_background, feature_names=fuzzy_feature_cols)
    print("Models loaded successfully.")
except Exception as e:
    print(f"Warning: Could not load models. Did you run train_models.py? Error: {e}")

# Fuzzy helpers
def fuzzy_low(x, a, b):
    if x <= a: return 1
    elif a < x < b: return (b - x) / (b - a)
    else: return 0

def fuzzy_medium(x, a, b, c):
    if a < x < b: return (x - a) / (b - a)
    elif b <= x < c: return (c - x) / (c - b)
    else: return 0

def fuzzy_high(x, b, c):
    if x >= c: return 1
    elif b < x < c: return (x - b) / (c - b)
    else: return 0

def fuzzy_transport(mode):
    if mode in ["Walking", "Bicycle"]: return [1.0, 0.0, 0.0]
    elif mode in ["Metro", "Public Transport"]: return [0.4, 0.6, 0.0]
    elif mode in ["Bike", "EV"]: return [0.0, 1.0, 0.0]
    else: return [0.0, 0.0, 1.0]

def convert_to_fuzzy(input_data: dict) -> pd.DataFrame:
    e = input_data.get("Home_Energy_Consumption_kWh", 0)
    eL, eM, eH = fuzzy_low(e, 0, 3), fuzzy_medium(e, 2, 4, 6), fuzzy_high(e, 4, 6)
    
    s = input_data.get("Steps_Walked", 0)
    sL, sM, sH = fuzzy_low(s, 0, 4000), fuzzy_medium(s, 3000, 8000, 12000), fuzzy_high(s, 8000, 12000)
    
    mode = input_data.get("Mode_of_Transport", "Car")
    tL, tM, tH = fuzzy_transport(mode)

    data = {
        'Energy_Low': eL, 'Energy_Med': eM, 'Energy_High': eH,
        'Steps_Low': sL, 'Steps_Med': sM, 'Steps_High': sH,
        'Transport_Low': tL, 'Transport_Mixed': tM, 'Transport_High': tH
    }
    return pd.DataFrame([data])

def get_recommendations(input_data: dict, carbon_level: str) -> list[dict]:
    """
    Rule-based recommendation engine for High and Medium carbon levels.
    """
    tips = []
    transport = input_data.get("Mode_of_Transport", "")
    energy = input_data.get("Home_Energy_Consumption_kWh", 0)
    steps = input_data.get("Steps_Walked", 0)

    if carbon_level in ["High", "Medium"]:
        # Logic 1: Car user
        if transport in ["Car", "Bus"]:
            tips.append({
                "priority": "high" if carbon_level == "High" else "medium",
                "icon": "🚇",
                "suggestion": "Switching from a car to public transport or carpooling can significantly lower your emissions."
            })
            
        # Logic 2: Energy usage
        if energy > 6:
            tips.append({
                "priority": "high" if carbon_level == "High" else "medium",
                "icon": "⚡",
                "suggestion": "Your home energy consumption is high (> 6 kWh). Consider reducing appliance use, switching to LED lighting, or using a smart thermostat."
            })
        elif energy > 4:
            tips.append({
                "priority": "medium",
                "icon": "💡",
                "suggestion": "Your energy usage is moderate. Consider reducing appliance usage during peak hours to lower your energy footprint."
            })

        # Logic 3: Activity
        if steps < 5000:
            tips.append({
                "priority": "medium",
                "icon": "🚶",
                "suggestion": "Increase your daily walking. It's an excellent low-carbon way to commute short distances and improves health."
            })
            
        # Catch-all if they somehow have High/Medium but didn't trigger specific rules
        if not tips:
            tips.append({
                "priority": "medium",
                "icon": "🌱",
                "suggestion": "Look for small eco-friendly lifestyle changes, like reducing screen time or optimizing home heating/cooling."
            })

    elif carbon_level == "Low":
        tips.append({
            "priority": "low",
            "icon": "🏆",
            "suggestion": "Great job! You are maintaining a low carbon footprint. Keep up the sustainable lifestyle!"
        })

    return tips


def get_predictions(input_data: dict):
    # 1. Clustering
    df_raw = pd.DataFrame([input_data])
    
    # Expects columns: Age, Work_Hours, ... etc. 
    # Must match train!
    # Let's ensure missing cols are filled with some defaults or handled.
    # The proxy clf will handle it exactly if it's the exact format.
    cluster_name = proxy_clf.predict(df_raw)[0]
    
    # 2. Classification
    df_fuzzy = convert_to_fuzzy(input_data)
    carbon_num = gbc.predict(df_fuzzy)[0]
    carbon_labels = {0: "Low", 1: "Medium", 2: "High"}
    carbon_label = carbon_labels.get(carbon_num, "Unknown")
    
    # 3. SHAP
    shap_vals = explainer(df_fuzzy.values)
    # SHAP output shape is (1, n_features, n_classes) for multi-class
    # Let's explain why they got the *current* predicted class
    class_idx = int(carbon_num)
    
    # Group the SHAP features roughly by their real-world feature
    grouped_shap = {
        "Energy Consumption": float(shap_vals.values[0, 0:3, class_idx].sum()),
        "Physical Activity": float(shap_vals.values[0, 3:6, class_idx].sum()),
        "Mode of Transport": float(shap_vals.values[0, 6:9, class_idx].sum())
    }
    
    return {
        "cluster_profile": cluster_name,
        "carbon_level": carbon_label,
        "carbon_score": int(carbon_num),
        "shap_explanation": grouped_shap,
        "recommendations": get_recommendations(input_data, carbon_label)
    }
