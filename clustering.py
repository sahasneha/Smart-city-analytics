import pandas as pd
import numpy as np

from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline

from sklearn.decomposition import PCA
from sklearn.cluster import KMeans, AgglomerativeClustering
from sklearn.metrics import silhouette_score, classification_report, confusion_matrix

import hdbscan
import shap

from sklearn.ensemble import GradientBoostingClassifier
from sklearn.model_selection import train_test_split

import warnings
warnings.filterwarnings("ignore")


# --- New Cell ---
df = pd.read_csv("smart_city_citizen_activity.csv")

df_original = df.copy()


# --- New Cell ---
categorical_cols = ["Gender", "Mode_of_Transport"]
numerical_cols = [
    "Age", "Work_Hours", "Shopping_Hours", "Entertainment_Hours",
    "Home_Energy_Consumption_kWh", "Charging_Station_Usage",
    "Steps_Walked", "Calories_Burned", "Sleep_Hours",
    "Social_Media_Hours", "Public_Events_Hours"
]



# --- New Cell ---
preprocessor = ColumnTransformer(
    transformers=[
        ("numerical", StandardScaler(), numerical_cols),
        ("categorical", OneHotEncoder(drop="first"), categorical_cols)
    ]
)

X_processed = preprocessor.fit_transform(df[numerical_cols + categorical_cols])


# --- New Cell ---
pca = PCA(n_components=5, random_state=42)
X_cluster = pca.fit_transform(X_processed)


# --- New Cell ---
hdb = hdbscan.HDBSCAN(
    min_cluster_size=int(0.05 * len(df)),
    min_samples=None
)

hdb_labels = hdb.fit_predict(X_cluster)
df["HDBSCAN_Label"] = hdb_labels


# --- New Cell ---
refined_labels = np.full(len(df), -1)
label_counter = 0

for cluster_id in np.unique(hdb_labels):
    if cluster_id == -1:
        continue

    indices = np.where(hdb_labels == cluster_id)[0]

    if len(indices) > 80:
        k = 3
        km = KMeans(n_clusters=k, random_state=42)
        sub_labels = km.fit_predict(X_cluster[indices])

        for sub in np.unique(sub_labels):
            refined_labels[indices[sub_labels == sub]] = label_counter
            label_counter += 1
    else:
        refined_labels[indices] = label_counter
        label_counter += 1

df["Refined_Label"] = refined_labels


# --- New Cell ---
# ✅ ADD THIS: Global KMeans partition (2nd independent clustering)

kmeans_global = KMeans(n_clusters=4, random_state=42)
df["KMeans_Global_Label"] = kmeans_global.fit_predict(X_cluster)


# --- New Cell ---

n = len(df)
co_assoc = np.zeros((n, n))

for i in range(n):
    for j in range(n):
        same = 0

        # Partition 1: HDBSCAN
        if df.loc[i, "HDBSCAN_Label"] == df.loc[j, "HDBSCAN_Label"]:
            same += 1

        # Partition 2: Global KMeans
        if df.loc[i, "KMeans_Global_Label"] == df.loc[j, "KMeans_Global_Label"]:
            same += 1

        co_assoc[i, j] = same / 2   # normalize (0, 0.5, 1)

agg = AgglomerativeClustering(
    n_clusters=4,
    metric="precomputed",
    linkage="average"
)

df["Cluster_Final"] = agg.fit_predict(1 - co_assoc)


# --- New Cell ---
cluster_stats = df.groupby("Cluster_Final").mean(numeric_only=True)


# --- New Cell ---
def auto_cluster_name(row):
    name_parts = []

    # 1️⃣ Activity Level (Steps)
    if row["Steps_Walked"] > 15000:
        name_parts.append("Eco-Active")
    elif row["Steps_Walked"] < 4000:
        name_parts.append("Sedentary")
    else:
        name_parts.append("Moderate-Active")

    # 2️⃣ Energy Usage
    if row["Home_Energy_Consumption_kWh"] > 5.5:
        name_parts.append("High-Energy")
    else:
        name_parts.append("Low-Energy")

    # 3️⃣ Work Pattern
    if row["Work_Hours"] > 8:
        name_parts.append("Professionals")
    else:
        name_parts.append("Urban")

    # 4️⃣ NEW: Age-Based Differentiation (KEY FIX)
    if row["Age"] > 55:
        name_parts.append("Senior")
    elif row["Age"] < 30:
        name_parts.append("Young")
    else:
        name_parts.append("Middle-Aged")

    return " ".join(name_parts)


# --- New Cell ---
cluster_stats = df.groupby("Cluster_Final").mean(numeric_only=True)
cluster_stats["Cluster_Name"] = cluster_stats.apply(auto_cluster_name, axis=1)

cluster_name_map = cluster_stats["Cluster_Name"].to_dict()
df["Cluster_Name"] = df["Cluster_Final"].map(cluster_name_map)

# Display unique cluster names
print("\nUnique cluster names:")
df.head()
print(df["Cluster_Name"].value_counts())


# --- New Cell ---
module1_output = df[[
    "Citizen_ID",
    "Cluster_Final",
    "Cluster_Name",
    "HDBSCAN_Label",
    "Refined_Label"
]]

module1_output


# --- New Cell ---
import matplotlib.pyplot as plt
import seaborn as sns

# Ensure PCA values exist
# (If already created, skip PCA computation)

plt.figure(figsize=(8,6))

sns.scatterplot(
    x=X_cluster[:, 0],   # PCA1
    y=X_cluster[:, 1],   # PCA2
    hue=df["Cluster_Name"],   # Unique names
    palette="Set2",
    s=40,
    alpha=0.8
)

plt.title("Final Hybrid Clustering Result (Unique Profiles)")
plt.xlabel("PCA1")
plt.ylabel("PCA2")
plt.legend(title="Cluster Profiles", bbox_to_anchor=(1.05,1))
plt.tight_layout()
plt.show()


# --- New Cell ---
sns.scatterplot(
    x=X_cluster[:, 0],
    y=X_cluster[:, 1],
    hue=df["Cluster_Name"],
    palette="Set2",
    s=50,
    edgecolor="black",
    linewidth=0.3,
    alpha=0.85
)


# --- New Cell ---
