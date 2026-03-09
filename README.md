# Smart Citizen Analysis Pipeline

This project contains machine learning models designed to analyze citizens' behaviors, identify lifestyle clusters, and predict their carbon impact based on daily activities such as transportation mode, energy consumption, and physical activity.

## Overview of the Models

We have two primary analytical models which operate on the same user profile data.

### 1. Citizen Profiling (Clustering)
This model segments citizens into distinct behavioral groups to understand community demographics and lifestyles better.
- **Input:** Full citizen profile (Age, Transport Mode, Work Hours, Energy Consumption, Steps Walked, etc.).
- **Methodology:** It uses an advanced Hybrid Ensemble Clustering approach. The data is first standardized and reduced using PCA. Then, two parallel clustering algorithms are run: HDBSCAN and KMeans. An ensemble co-association matrix merges their results, and a final Agglomerative Clustering assigns the citizen to a robust archetype.
- **Output:** A dynamically generated profile name, such as *Eco-Active Low-Energy Urban Senior*.

### 2. Carbon Footprint Prediction (Classification)
This model predicts a citizen's carbon footprint level (Low, Medium, or High) and provides explanations for *why* they received that prediction.
- **Input:** Specific lifestyle factors (Energy Consumption, Steps Walked, Mode of Transport).
- **Methodology:** The model uses **Fuzzy Logic** to translate strict continuous values (like "15000 steps" or "4.2 kWh") into fuzzy membership features (e.g., "70% High Steps, 30% Medium Steps"). These fuzzy features are fed into a **Gradient Boosting Classifier (GBC)**.
- **Explainability:** The model uses SHAP values to explain which lifestyle factors contributed most to the prediction (e.g., explaining that high home energy usage pushed a user into the "High Carbon" category).

## Potential to Combine the Models

**Yes, these models can and should be combined.** Both models take the exact same source data (`smart_city_citizen_activity.csv`) but provide different, complementary insights. 

A unified pipeline would take a single citizen's data and run it through both branches simultaneously:
1. **Branch A:** Feeds the full profile into the clustering preprocessor and outputs the citizen's archetype.
2. **Branch B:** Feeds the relevant metrics into the fuzzy logic converter and GBC model to output the estimated carbon level and feature importance.

The output would be a comprehensive response: *"This citizen belongs to the Eco-Active Profile, and has a Low Carbon Footprint primarily due to their high walking activity."*
