"""
todo_logic.py
-------------
Loads the trained artifacts produced by train_model.py and exposes
analyze_task() / clean_predictions() / predict_priority(), ported
directly from the notebook's "INTELLIGENT TO-DO LIST WITH AI TASK
ANALYSIS" cell. No training happens here — this only loads what
train_model.py already saved.
"""

import pandas as pd
import joblib

ARTIFACT_PATH = "model_artifacts.pkl"

_artifacts = None


def load_artifacts():
    """Load (and cache) the trained model artifacts from disk."""
    global _artifacts
    if _artifacts is None:
        _artifacts = joblib.load(ARTIFACT_PATH)
    return _artifacts


def analyze_task(task):
    artifacts = load_artifacts()
    nlp_models = artifacts["nlp_models"]
    nlp_defaults = artifacts["nlp_defaults"]
    prediction_targets = artifacts["prediction_targets"]

    task = str(task).strip().lower()
    predictions = {}

    for target in prediction_targets:
        if target not in nlp_models:
            predictions[target] = None
        elif nlp_models[target] is None:
            predictions[target] = nlp_defaults[target]
        else:
            try:
                predictions[target] = nlp_models[target].predict([task])[0]
            except Exception:
                predictions[target] = nlp_defaults[target]

    return predictions


def encode_for_priority_model(task_info):
    artifacts = load_artifacts()
    encoders = artifacts["encoders"]
    df = artifacts["df"]

    new_task = pd.DataFrame({
        "Task Category": [task_info["Task Category"]],
        "Estimated Time": [task_info["Estimated Time"]],
        "Deadline": [task_info["Deadline"]],
        "Completion Status": [task_info["Completion Status"]],
        "Urgency": [task_info["Urgency"]],
        "Importance": [task_info["Importance"]],
    })

    for column in new_task.columns:
        if column not in encoders:
            continue

        valid_values = list(encoders[column].classes_)
        value = str(new_task.loc[0, column]).strip()

        if value not in valid_values:
            if column in df.columns:
                value = str(df[column].mode()[0]).strip()
            else:
                value = valid_values[0]

        new_task.loc[0, column] = value
        new_task[column] = encoders[column].transform(new_task[column])

    return new_task


def predict_priority(task_information):
    artifacts = load_artifacts()
    encoders = artifacts["encoders"]
    best_model = artifacts["best_model"]

    encoded_task = encode_for_priority_model(task_information)
    prediction = best_model.predict(encoded_task)
    priority = encoders["Priority Level"].inverse_transform(prediction)[0]
    return priority


def clean_predictions(task_information):
    artifacts = load_artifacts()
    df = artifacts["df"]

    cleaned = task_information.copy()

    try:
        urgency = int(float(cleaned["Urgency"]))
    except Exception:
        urgency = int(df["Urgency"].mode()[0])
    urgency = max(1, min(5, urgency))

    try:
        importance = int(float(cleaned["Importance"]))
    except Exception:
        importance = int(df["Importance"].mode()[0])
    importance = max(1, min(5, importance))

    cleaned["Urgency"] = urgency
    cleaned["Importance"] = importance

    return cleaned


def prioritize(task_text):
    """Convenience wrapper: run the full pipeline for one task string
    and return a flat result dict ready for display."""
    analysis = analyze_task(task_text)
    analysis = clean_predictions(analysis)
    priority = predict_priority(analysis)
    analysis["Priority Level"] = priority

    return {
        "Task": task_text,
        "Priority": priority,
        "Category": analysis["Task Category"],
        "Estimated Time": analysis["Estimated Time"],
        "Deadline": analysis["Deadline"],
        "Urgency": analysis["Urgency"],
        "Importance": analysis["Importance"],
        "Completion Status": analysis["Completion Status"],
    }
