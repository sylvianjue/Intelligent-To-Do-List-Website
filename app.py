"""
app.py
------
The backend for the Intelligent To-Do List website.

- Serves the frontend (templates/index.html + static/style.css + static/script.js)
- Exposes one API route, POST /api/prioritize, which the frontend calls
  with a list of task descriptions and gets back ranked, AI-scored results.

Run locally with:  python app.py
Deployed on Railway with:  gunicorn app:app  (see Procfile)
"""

import os

from flask import Flask, render_template, request, jsonify

from todo_logic import prioritize, ARTIFACT_PATH

app = Flask(__name__)

PRIORITY_RANK = {"High": 3, "Medium": 2, "Low": 1}


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "model_loaded": os.path.exists(ARTIFACT_PATH)})


@app.route("/api/prioritize", methods=["POST"])
def api_prioritize():
    if not os.path.exists(ARTIFACT_PATH):
        return jsonify({
            "error": "Model not trained yet. Run train_model.py first."
        }), 503

    data = request.get_json(silent=True) or {}
    tasks = data.get("tasks", [])

    # Clean up input: strings only, no blanks, reasonable length cap
    tasks = [str(t).strip()[:300] for t in tasks if str(t).strip()]

    if not tasks:
        return jsonify({"error": "No tasks provided."}), 400

    try:
        results = [prioritize(t) for t in tasks]
    except Exception as exc:  # pragma: no cover - defensive
        return jsonify({"error": f"Could not analyze tasks: {exc}"}), 500

    results.sort(
        key=lambda t: (
            PRIORITY_RANK.get(str(t["Priority"]).title(), 0),
            t["Urgency"],
            t["Importance"],
        ),
        reverse=True,
    )

    return jsonify({"results": results})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
