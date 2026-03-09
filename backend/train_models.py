import pandas as pd
import numpy as np
import joblib
import warnings
import os

from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
import hdbscan

warnings.filterwarnings("ignore")

def train_and_save():
    print("Loading data...")
    # Go up one dir since we are in backend/
    df = pd.read_csv("../smart_city_citizen_activity.csv")
    
    os.makedirs("models", exist_ok=True)
    
    # ---------------------------------------------------------
    # PART 1: CLUSTERING (Ensemble -> Proxy Classifier)
    # ---------------------------------------------------------
    print("Training Clustering Pipeline...")
    categorical_cols = ["Gender", "Mode_of_Transport"]
    numerical_cols = [
        "Age", "Work_Hours", "Shopping_Hours", "Entertainment_Hours",
        "Home_Energy_Consumption_kWh", "Charging_Station_Usage",
        "Steps_Walked", "Calories_Burned", "Sleep_Hours",
        "Social_Media_Hours", "Public_Events_Hours"
    ]

    preprocessor = ColumnTransformer(
        transformers=[
            ("numerical", StandardScaler(), numerical_cols),
            ("categorical", OneHotEncoder(drop="first", handle_unknown='ignore'), categorical_cols)
        ]
    )

    X_processed = preprocessor.fit_transform(df)
    
    pca = PCA(n_components=5, random_state=42)
    X_cluster = pca.fit_transform(X_processed)

    # 1. HDBSCAN
    hdb = hdbscan.HDBSCAN(min_cluster_size=int(0.05 * len(df)), min_samples=None)
    hdb_labels = hdb.fit_predict(X_cluster)
    df["HDBSCAN_Label"] = hdb_labels

    # 2. KMeans Global
    kmeans_global = KMeans(n_clusters=4, random_state=42)
    df["KMeans_Global_Label"] = kmeans_global.fit_predict(X_cluster)

    # 3. Co-association & Agglomerative
    n = len(df)
    # For speed / memory, we'll sample if needed, but the original script ran it full.
    # To ensure train_models runs fast and doesn't blow up memory on huge datasets:
    # Actually the dataset is about 2000 rows (CSV is 62KB). O(N^2) is 4M elements, fine.
    
    co_assoc = np.zeros((n, n), dtype=np.float16) # use float16 to save memory
    h_labels = df["HDBSCAN_Label"].values
    k_labels = df["KMeans_Global_Label"].values

    # Vectorized co-association
    for i in range(n):
        same_hdb = (h_labels == h_labels[i]).astype(float)
        same_kmeans = (k_labels == k_labels[i]).astype(float)
        co_assoc[i, :] = (same_hdb + same_kmeans) / 2.0

    agg = AgglomerativeClustering(n_clusters=4, metric="precomputed", linkage="average")
    # memory heavy fit, but ok for small N
    df["Cluster_Final"] = agg.fit_predict(1 - co_assoc)

    # Naming logic
    def auto_cluster_name(row):
        name_parts = []
        if row["Steps_Walked"] > 15000: name_parts.append("Eco-Active")
        elif row["Steps_Walked"] < 4000: name_parts.append("Sedentary")
        else: name_parts.append("Moderate-Active")

        if row["Home_Energy_Consumption_kWh"] > 5.5: name_parts.append("High-Energy")
        else: name_parts.append("Low-Energy")

        if row["Work_Hours"] > 8: name_parts.append("Professionals")
        else: name_parts.append("Urban")

        if row["Age"] > 55: name_parts.append("Senior")
        elif row["Age"] < 30: name_parts.append("Young")
        else: name_parts.append("Middle-Aged")
        return " ".join(name_parts)

    cluster_stats = df.groupby("Cluster_Final").mean(numeric_only=True)
    cluster_stats["Cluster_Name"] = cluster_stats.apply(auto_cluster_name, axis=1)
    cluster_name_map = cluster_stats["Cluster_Name"].to_dict()
    df["Cluster_Name"] = df["Cluster_Final"].map(cluster_name_map)

    # Proxy Classifier to predict cluster names from raw data!
    # This solves the issue of AgglomerativeClustering lacking a .predict() method
    target_names = df["Cluster_Name"]
    from sklearn.pipeline import Pipeline
    proxy_clf = Pipeline([
        ("preprocessor", preprocessor),
        ("clf", RandomForestClassifier(n_estimators=100, random_state=42))
    ])
    proxy_clf.fit(df[numerical_cols + categorical_cols], target_names)

    joblib.dump(proxy_clf, "models/clustering_proxy.pkl")
    print("✅ Clustering Models Saved.")


    # ---------------------------------------------------------
    # PART 2: CLASSIFICATION (Fuzzy Features -> GBC)
    # ---------------------------------------------------------
    print("Training Classification Pipeline...")
    
    # 1. Generate Targets
    def fuzzy_target(row):
        if row["Home_Energy_Consumption_kWh"] > 6.5: return 2
        if row["Mode_of_Transport"] in ["Car", "Bus"] and row["Home_Energy_Consumption_kWh"] > 4.5: return 2
        if row["Mode_of_Transport"] in ["Walking", "Bicycle"]: return 0
        if row["Mode_of_Transport"] in ["Metro", "Public Transport"] and row["Home_Energy_Consumption_kWh"] < 4: return 0
        return 1

    df["Carbon_Level"] = df.apply(fuzzy_target, axis=1)

    # 2. Fuzzy Convert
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

    fuzzy_data = []
    for _, row in df.iterrows():
        e = row["Home_Energy_Consumption_kWh"]
        eL, eM, eH = fuzzy_low(e, 0, 3), fuzzy_medium(e, 2, 4, 6), fuzzy_high(e, 4, 6)
        
        s = row["Steps_Walked"]
        sL, sM, sH = fuzzy_low(s, 0, 4000), fuzzy_medium(s, 3000, 8000, 12000), fuzzy_high(s, 8000, 12000)
        
        tL, tM, tH = fuzzy_transport(row["Mode_of_Transport"])

        fuzzy_data.append({
            'Energy_Low': eL, 'Energy_Med': eM, 'Energy_High': eH,
            'Steps_Low': sL, 'Steps_Med': sM, 'Steps_High': sH,
            'Transport_Low': tL, 'Transport_Mixed': tM, 'Transport_High': tH
        })

    df_fuzzy = pd.DataFrame(fuzzy_data)
    
    fuzzy_feature_cols = [
        'Energy_Low','Energy_Med','Energy_High',
        'Steps_Low','Steps_Med','Steps_High',
        'Transport_Low','Transport_Mixed','Transport_High'
    ]
    X = df_fuzzy[fuzzy_feature_cols]
    y = df["Carbon_Level"]

    gbc = GradientBoostingClassifier(n_estimators=200, learning_rate=0.08, max_depth=3, random_state=42)
    gbc.fit(X, y)
    
    joblib.dump(gbc, "models/carbon_gbc.pkl")
    print("✅ Classification Model Saved.")

    # ---------------------------------------------------------
    # PART 3: SHAP Explainer
    # ---------------------------------------------------------
    import shap
    print("Generating SHAP Explainer...")
    
    # Needs a background dataset
    X_np = X.values
    background = shap.sample(X_np, 50, random_state=42)
    explainer = shap.Explainer(gbc.predict_proba, background, feature_names=fuzzy_feature_cols)
    
    # Save the background for creating a new explainer at runtime,
    # or save the explainer directly. Usually saving background is safer across versions.
    joblib.dump(background, "models/shap_background.pkl")
    joblib.dump(fuzzy_feature_cols, "models/fuzzy_feature_cols.pkl")
    print("✅ SHAP Assets Saved.")
    
    print("\nTraining Complete! Models ready for Inference.")

if __name__ == "__main__":
    train_and_save()
