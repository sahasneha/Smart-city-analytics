import pandas as pd
import numpy as np
import warnings
warnings.filterwarnings("ignore")

# 1. Load Dataset
df = pd.read_csv("smart_city_citizen_activity.csv")

# --- STEP A: GENERATE TARGETS (Restored & Balanced) ---
def fuzzy_target(row):
    # --- HIGH CARBON RULES ---
    # 1. High Energy is the strongest predictor
    if row["Home_Energy_Consumption_kWh"] > 6.5:
        return 2
    # 2. Driving a Car/Bus is High Carbon unless you have VERY low energy
    if row["Mode_of_Transport"] in ["Car", "Bus"] and row["Home_Energy_Consumption_kWh"] > 4.5:
        return 2

    # --- LOW CARBON RULES ---
    # 3. Walking/Biking is Low Carbon
    if row["Mode_of_Transport"] in ["Walking", "Bicycle"]:
        return 0
    # 4. Public Transport + Low Energy = Low Carbon (This is the rule that failed before, fixed now)
    if row["Mode_of_Transport"] in ["Metro", "Public Transport"] and row["Home_Energy_Consumption_kWh"] < 4:
        return 0

    # --- MEDIUM RULES ---
    return 1

df["Carbon_Level"] = df.apply(fuzzy_target, axis=1)

# --- STEP B: DEFINE MEMBERSHIP FUNCTIONS (Aligned) ---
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

# *** CRITICAL FIX HERE ***
# We now give "Metro" and "Public Transport" a partial "Low" score
# so the inputs match the target logic.
def fuzzy_transport(mode):
    if mode in ["Walking", "Bicycle"]:
        return [1.0, 0.0, 0.0]    # 100% Low
    elif mode in ["Metro", "Public Transport"]:
        return [0.4, 0.6, 0.0]    # 40% Low, 60% Medium (Matches the new rule!)
    elif mode in ["Bike", "EV"]:
        return [0.0, 1.0, 0.0]    # 100% Medium
    else:
        return [0.0, 0.0, 1.0]    # 100% High (Car/Bus)

# --- STEP C: GENERATE FUZZY FEATURES ---
fuzzy_data = []

for _, row in df.iterrows():
    # Energy
    e = row["Home_Energy_Consumption_kWh"]
    eL = fuzzy_low(e, 0, 3)
    eM = fuzzy_medium(e, 2, 4, 6)
    eH = fuzzy_high(e, 4, 6)

    # Steps (Simplified for clarity)
    s = row["Steps_Walked"]
    sL = fuzzy_low(s, 0, 4000)
    sM = fuzzy_medium(s, 3000, 8000, 12000)
    sH = fuzzy_high(s, 8000, 12000)

    # Transport
    tL, tM, tH = fuzzy_transport(row["Mode_of_Transport"])

    fuzzy_data.append({
        'Energy_Low': eL, 'Energy_Med': eM, 'Energy_High': eH,
        'Steps_Low': sL, 'Steps_Med': sM, 'Steps_High': sH,
        'Transport_Low': tL, 'Transport_Mixed': tM, 'Transport_High': tH,
        'Carbon_Level': row["Carbon_Level"]
    })

df_fuzzy = pd.DataFrame(fuzzy_data)
print("Fuzzy Logic updated. Ready for training.")
print(df_fuzzy["Carbon_Level"].value_counts())

# --- New Cell ---
# =========================================================
# HF-GBC CLASSIFICATION (NO FEATURE CHANGES – CLEAN FIX)
# =========================================================

from sklearn.model_selection import train_test_split
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import accuracy_score, classification_report
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import PatternFill


# =========================================================
# 1. Prepare Input (EXACT ORIGINAL FUZZY FEATURES ONLY)
# =========================================================

fuzzy_feature_cols = [
    'Energy_Low','Energy_Med','Energy_High',
    'Steps_Low','Steps_Med','Steps_High',
    'Transport_Low','Transport_Mixed','Transport_High'
]

X = df_fuzzy[fuzzy_feature_cols]   # ← EXACT same as original design
y = df_fuzzy["Carbon_Level"]


# =========================================================
# 2. Train-Test Split
# =========================================================

X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.2,
    random_state=42,
    stratify=y
)


# =========================================================
# 3. Model (UNCHANGED)
# =========================================================

model = GradientBoostingClassifier(
    n_estimators=200,
    learning_rate=0.08,
    max_depth=3,
    random_state=42
)


# =========================================================
# 4. Train
# =========================================================

print("Training Gradient Boosting on Fuzzy Features...")
model.fit(X_train, y_train)


# =========================================================
# 5. Evaluation
# =========================================================

y_train_pred = model.predict(X_train)
y_test_pred  = model.predict(X_test)

train_acc = accuracy_score(y_train, y_train_pred)
test_acc  = accuracy_score(y_test,  y_test_pred)

print("\n==============================")
print(" HF-GBC PERFORMANCE ")
print("==============================")
print(f"Training Accuracy : {train_acc*100:.2f}%")
print(f"Test Accuracy     : {test_acc*100:.2f}%")
print("==============================")

print("\nClassification Report:")
print(classification_report(y_test, y_test_pred,
                            target_names=["Low","Medium","High"]))


# =========================================================
# 6. Add Predictions
# =========================================================

df_fuzzy["Predicted_Carbon"] = model.predict(X)


# =========================================================
# 7. Save Files (only formatting, NO learning change)
# =========================================================

# ---- Fuzzy features file
fuzzy_out = df_fuzzy.copy()
fuzzy_out["Citizen_ID"] = df["Citizen_ID"]
fuzzy_out[["Citizen_ID"] + fuzzy_feature_cols].to_csv("Fuzzy_Features.csv", index=False)

print("✅ Saved: Fuzzy_Features.csv")


# ---- Prediction file with red mismatches
results_df = pd.DataFrame({
    "Citizen_ID": df["Citizen_ID"],
    "Carbon_Level": df_fuzzy["Carbon_Level"],
    "Predicted_Carbon": df_fuzzy["Predicted_Carbon"]
})

results_df["Mismatch_Flag"] = (
    results_df["Carbon_Level"] != results_df["Predicted_Carbon"]
).astype(int)

excel_file = "Carbon_Predictions.xlsx"
results_df.to_excel(excel_file, index=False)

wb = load_workbook(excel_file)
ws = wb.active
red = PatternFill(start_color="FFCCCC", end_color="FFCCCC", fill_type="solid")

for r in range(2, len(results_df)+2):
    if ws[f"D{r}"].value == 1:
        for c in range(1,5):
            ws.cell(row=r, column=c).fill = red

wb.save(excel_file)

print("✅ Saved: Carbon_Predictions.xlsx (mismatches highlighted)")


# ---- Full dataset backup
df_fuzzy.to_csv("Fuzzy_GBC_Results.csv", index=False)
print("✅ Saved: Fuzzy_GBC_Results.csv")


# --- New Cell ---
# =========================================================
# PART 2: SHAP Explainability (Human-Friendly Version)
# =========================================================

import shap
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ---------------------------------------------------------
# 1. Prepare data
# ---------------------------------------------------------

# Model input (unchanged)
X_np = X.values
feature_names = X.columns.tolist()

# SHAP background
background = shap.sample(X_np, 50, random_state=42)

# SHAP explainer (multi-class safe)
explainer = shap.Explainer(
    model.predict_proba,
    background,
    feature_names=feature_names
)

# Sample for explanation
X_sample = X_np[:100]

# Compute SHAP values
shap_values = explainer(X_sample)

print("SHAP values shape:", shap_values.values.shape)
# (samples, features, classes)

# ---------------------------------------------------------
# 2. GROUP FUZZY FEATURES INTO HUMAN CONCEPTS
# ---------------------------------------------------------

# Mapping fuzzy → human concepts
feature_groups = {
    "Home Energy Consumption": [
        "Energy_Low", "Energy_Med", "Energy_High"
    ],
    "Physical Activity (Steps)": [
        "Steps_Low", "Steps_Med", "Steps_High"
    ],
    "Mode of Transport": [
        "Transport_Low", "Transport_Mixed", "Transport_High"
    ]
}

# Build grouped SHAP values
grouped_shap = {}

for class_idx, class_name in enumerate(["Low", "Medium", "High"]):
    grouped_shap[class_name] = {}

    for group, features in feature_groups.items():
        idxs = [feature_names.index(f) for f in features]
        grouped_shap[class_name][group] = shap_values.values[:, idxs, class_idx].sum(axis=1)

# Convert to DataFrame for plotting
grouped_shap_df = {
    cls: pd.DataFrame(grouped_shap[cls])
    for cls in grouped_shap
}

# ---------------------------------------------------------
# 3. GLOBAL EXPLANATION (SIMPLE BAR PLOTS)
# ---------------------------------------------------------

for cls in ["Low", "Medium", "High"]:
    print(f"\nGlobal SHAP explanation for class: {cls}")

    mean_abs_shap = grouped_shap_df[cls].abs().mean().sort_values(ascending=False)

    mean_abs_shap.plot(
        kind="bar",
        title=f"Key Factors Influencing {cls} Carbon Impact",
        ylabel="Average Impact",
        xlabel="Lifestyle Factors",
        color="steelblue"
    )

    plt.tight_layout()
    plt.show()

# ---------------------------------------------------------
# 4. LOCAL EXPLANATION (SINGLE CITIZEN – STORY FORM)
# ---------------------------------------------------------

citizen_index = 5
print(f"\nLocal explanation for Citizen index {citizen_index}")

local_contrib = {}

for group, features in feature_groups.items():
    idxs = [feature_names.index(f) for f in features]
    local_contrib[group] = shap_values.values[citizen_index, idxs, 1].sum()  # Medium class

local_df = pd.Series(local_contrib).sort_values()

local_df.plot(
    kind="barh",
    title="Why this citizen was classified as Medium Carbon",
    xlabel="Contribution to Prediction",
    color=["green" if v < 0 else "red" for v in local_df]
)

plt.tight_layout()
plt.show()

# ---------------------------------------------------------
# 5. Save SHAP values (for reproducibility)
# ---------------------------------------------------------

np.save("HF_GBC_SHAP_Values.npy", shap_values.values)
print("\nSaved SHAP values as HF_GBC_SHAP_Values.npy")


# --- New Cell ---
# =========================================================
# STEP 5.8 – ENHANCED RULE-BASED VALIDATION (7 RULES)
# =========================================================

print("\n==============================")
print(" RULE-BASED VALIDATION ")
print("==============================")

def rule_based_carbon(row):

    transport = row["Mode_of_Transport"]
    energy = row["Home_Energy_Consumption_kWh"]
    steps = row["Steps_Walked"]

    # --------------------------
    # HIGH CARBON RULES
    # --------------------------

    # Rule 1: Car/Bus + very high energy
    if transport in ["Car", "Bus"] and energy > 6:
        return "High"

    # Rule 2: Extremely high home energy
    if energy > 7:
        return "High"

    # Rule 3: Very low activity + motorized transport
    if steps < 3000 and transport in ["Car", "Bus", "Metro", "Public Transport"]:
        return "High"


    # --------------------------
    # LOW CARBON RULES
    # --------------------------

    # Rule 4: Walking/Bicycle + high steps
    if transport in ["Walking", "Bicycle"] and steps > 12000:
        return "Low"

    # Rule 5: Public transport + low energy
    if transport in ["Metro", "Public Transport"] and energy < 4:
        return "Low"

    # Rule 6: EV/Bike + moderate activity
    if transport in ["EV", "Bike"] and steps > 8000:
        return "Low"


    # --------------------------
    # DEFAULT RULE_types
    # --------------------------

    # Rule 7: Otherwise Medium
    return "Medium"


# Apply rules
df_fuzzy["Carbon_Rule"] = df_fuzzy.apply(rule_based_carbon, axis=1)


# Map predicted numeric to labels
label_map = {0: "Low", 1: "Medium", 2: "High"}
df_fuzzy["Predicted_Label"] = df_fuzzy["Predicted_Carbon"].map(label_map)


# Agreement calculation
df_fuzzy["Mismatch_Flag"] = (
    df_fuzzy["Predicted_Label"] != df_fuzzy["Carbon_Rule"]
).astype(int)

agreement = (1 - df_fuzzy["Mismatch_Flag"].mean()) * 100

print(f"Agreement between HF-GBC and Rules: {agreement:.2f}%")

df_fuzzy.to_csv("Rule_Validation_Results.csv", index=False)
print("Saved: Rule_Validation_Results.csv")


# --- New Cell ---
