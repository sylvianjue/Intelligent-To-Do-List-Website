"""
train_model.py
---------------
Standalone (non-Colab) version of the data cleaning + model training
pipeline from FINAL_AI_Project_Group_1_with_UI.ipynb.

Run this once (or whenever the CSV changes):
    python train_model.py

It reads Student_Task_Prioritization_Survey.csv from the same folder,
reproduces every cleaning / encoding / training step from the notebook,
picks the best-performing classifier, trains the per-field NLP models
used by the "Intelligent To-Do List" analyzer, and saves everything
the app needs into model_artifacts.pkl.
"""

import pandas as pd
import numpy as np
import joblib

from sklearn.preprocessing import LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline

CSV_PATH = "Student_Task_Prioritization_Survey.csv"
ARTIFACT_PATH = "model_artifacts.pkl"


def main():
    print("=" * 65)
    print("TRAINING — INTELLIGENT TO-DO LIST")
    print("=" * 65)

    # ------------------------------------------------------------
    # 1. Load data
    # ------------------------------------------------------------
    df = pd.read_csv(CSV_PATH)
    print(f"Loaded {len(df)} rows from {CSV_PATH}")

    # Force plain numpy/object dtypes instead of pandas' newer Arrow-backed
    # string dtype. Without this, the saved artifacts can only be unpickled
    # on a machine that also has the `pyarrow` package installed — which
    # caused "No module named 'pyarrow'" when deployed somewhere that
    # didn't have it. Plain object dtype has no such dependency.
    for column in df.columns:
        if df[column].dtype == "object" or str(df[column].dtype) == "str":
            df[column] = df[column].astype(object)

    # ------------------------------------------------------------
    # 2. Remove Timestamp column
    # ------------------------------------------------------------
    if "Timestamp" in df.columns:
        df.drop(columns=["Timestamp"], inplace=True)

    # ------------------------------------------------------------
    # 3. Remove broken emoji characters
    # ------------------------------------------------------------
    for column in df.select_dtypes(include="object").columns:
        df[column] = (
            df[column]
            .str.encode("ascii", "ignore")
            .str.decode("ascii")
        )

    # ------------------------------------------------------------
    # 4. Clean: duplicates, whitespace, casing
    # ------------------------------------------------------------
    df.drop_duplicates(inplace=True)

    text_columns = df.select_dtypes(include="object").columns
    for column in text_columns:
        df[column] = df[column].str.strip()
    for column in text_columns:
        df[column] = df[column].str.title()

    print("Dataset shape after cleaning:", df.shape)

    # ------------------------------------------------------------
    # 5. Rename columns to friendly names
    # ------------------------------------------------------------
    df.rename(columns={
        "What task are you currently working on?\nExample: work on a group project, finish french assignment, clean room, go to the gym, dinner with a friend, budget monthly expense, study for a math quiz, etc.": "Task Description",
        "Which category best describes this task?": "Task Category",
        "Approximately how long will it take to complete this task?": "Estimated Time",
        "  When do you need to complete this task?  ": "Deadline",
        "  What is the current status of this task?  ": "Completion Status",
        "  How urgent is this task?  ": "Urgency",
        "  How important is this task to you?  ": "Importance",
        "  What priority would you assign to this task?  ": "Priority Level"
    }, inplace=True)

    # ------------------------------------------------------------
    # 6. Feature engineering — label encode categorical columns
    # ------------------------------------------------------------
    df_encoded = df.copy()
    encoders = {}
    categorical_columns = df_encoded.select_dtypes(include="object").columns

    for column in categorical_columns:
        encoder = LabelEncoder()
        df_encoded[column] = encoder.fit_transform(df_encoded[column])
        encoders[column] = encoder

    print("Categorical variables encoded.")

    # ------------------------------------------------------------
    # 7. Features / target
    # ------------------------------------------------------------
    X = df_encoded.drop(columns=["Task Description", "Priority Level"])
    y = df_encoded["Priority Level"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    print("Training samples:", len(X_train), " Testing samples:", len(X_test))

    # ------------------------------------------------------------
    # 8. Train the four classifiers
    # ------------------------------------------------------------
    decision_tree = DecisionTreeClassifier(random_state=42)
    random_forest = RandomForestClassifier(random_state=42)
    logistic_regression = LogisticRegression(max_iter=1000)
    knn = KNeighborsClassifier()

    decision_tree.fit(X_train, y_train)
    random_forest.fit(X_train, y_train)
    logistic_regression.fit(X_train, y_train)
    knn.fit(X_train, y_train)

    print("All models trained.")

    # ------------------------------------------------------------
    # 9. Evaluate + pick best model (same logic as the notebook)
    # ------------------------------------------------------------
    models = {
        "Decision Tree": decision_tree,
        "Random Forest": random_forest,
        "Logistic Regression": logistic_regression,
        "K-Nearest Neighbors": knn,
    }

    results = []
    for name, model in models.items():
        predictions = model.predict(X_test)
        accuracy = accuracy_score(y_test, predictions)
        precision = precision_score(y_test, predictions, average="weighted", zero_division=0)
        recall = recall_score(y_test, predictions, average="weighted", zero_division=0)
        f1 = f1_score(y_test, predictions, average="weighted", zero_division=0)
        results.append([name, accuracy, precision, recall, f1])

    results_df = pd.DataFrame(
        results, columns=["Model", "Accuracy", "Precision", "Recall", "F1 Score"]
    )
    results_df = results_df.sort_values(by="Accuracy", ascending=False)
    print("\nModel comparison:")
    print(results_df.to_string(index=False))

    best_model_name = results_df.iloc[0]["Model"]
    print("\nBest performing model:", best_model_name)

    if best_model_name == "Decision Tree":
        best_model = decision_tree
    elif best_model_name == "Random Forest":
        best_model = random_forest
    elif best_model_name == "Logistic Regression":
        best_model = logistic_regression
    else:
        best_model = knn

    # ------------------------------------------------------------
    # 10. Train the per-field NLP models used by analyze_task()
    # ------------------------------------------------------------
    df["Task Description"] = (
        df["Task Description"].fillna("").astype(str).str.strip().str.lower()
    )

    prediction_targets = [
        "Task Category",
        "Estimated Time",
        "Deadline",
        "Urgency",
        "Importance",
        "Completion Status",
    ]

    nlp_models = {}
    nlp_defaults = {}

    for target in prediction_targets:
        if target not in df.columns:
            continue

        training_data = df[
            (df["Task Description"] != "") & (df[target].notna())
        ][["Task Description", target]].copy()

        training_data[target] = training_data[target].astype(str).str.strip()

        if len(training_data) == 0:
            continue

        nlp_defaults[target] = training_data[target].mode()[0]

        if training_data[target].nunique() < 2:
            nlp_models[target] = None
            continue

        model = Pipeline([
            ("tfidf", TfidfVectorizer(
                lowercase=True, strip_accents="unicode", ngram_range=(1, 2), min_df=1
            )),
            ("classifier", LogisticRegression(random_state=42, max_iter=1000)),
        ])
        model.fit(training_data["Task Description"], training_data[target])
        nlp_models[target] = model

    print("AI language models trained for:", list(nlp_models.keys()))

    # ------------------------------------------------------------
    # 11. Save everything the app needs
    # ------------------------------------------------------------
    # Re-force plain object dtype one more time — the .str.strip() /
    # .str.lower() calls above can re-introduce pandas' Arrow-backed
    # string dtype even after the earlier cast.
    for column in df.columns:
        if df[column].dtype == "object" or str(df[column].dtype) == "str":
            df[column] = df[column].astype(object)

    artifacts = {
        "df": df,                      # cleaned dataframe (used for mode() fallbacks)
        "encoders": encoders,          # LabelEncoders per categorical column
        "best_model": best_model,
        "best_model_name": best_model_name,
        "results_df": results_df,
        "nlp_models": nlp_models,
        "nlp_defaults": nlp_defaults,
        "prediction_targets": prediction_targets,
    }

    joblib.dump(artifacts, ARTIFACT_PATH)
    print(f"\nSaved trained artifacts to {ARTIFACT_PATH}")
    print("You can now run: streamlit run app.py")


if __name__ == "__main__":
    main()
