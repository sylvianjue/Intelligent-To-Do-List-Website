# Intelligent To-Do List — Website

This is a website version of the Intelligent To-Do List. You type in
tasks, and the AI tells you which one to do first.

## What's in this folder

- `app.py` — the backend. Loads the trained AI model and answers
  requests from the website.
- `todo_logic.py` — the AI logic (same as the notebook), used by `app.py`.
- `train_model.py` — trains the AI model from the CSV file. You only
  need to run this if you want to retrain on new data.
- `model_artifacts.pkl` — the already-trained model. The website uses
  this file directly, so you don't have to train anything to run it.
- `Student_Task_Prioritization_Survey.csv` — the training data.
- `templates/index.html` — the webpage itself.
- `static/style.css` — the look of the page (colors, spacing, dark mode).
- `static/script.js` — what happens when you click buttons (add task,
  remove task, get priorities).
- `requirements.txt` — the list of Python tools the app needs.
- `Procfile` — tells Railway how to start the app.

## Running it on your own computer

1. Open this folder in a terminal (VS Code has one built in: Terminal → New Terminal).
2. Install the needed tools:
   ```
   pip install -r requirements.txt
   ```
3. Start the app:
   ```
   python app.py
   ```
4. Open your browser and go to:
   ```
   http://localhost:5000
   ```

That's it. Type some tasks, click "Prioritize My Tasks," and you'll
see them ranked.

## Putting it online with Railway

1. Put this folder in a GitHub repo (Railway deploys from GitHub).
   - Create a new repo on GitHub.
   - Upload all the files in this folder to it.
2. Go to [railway.com](https://railway.com) and log in.
3. Click **New Project** → **Deploy from GitHub repo**.
4. Pick the repo you just made.
5. Railway will read `requirements.txt` and `Procfile` automatically
   and start building. You don't need to type any settings by hand.
6. When it's done, Railway gives you a public web address
   (something like `yourapp.up.railway.app`). Open it — that's your
   live website.

If the build fails, the most common cause is a missing file — make
sure `model_artifacts.pkl` was actually uploaded to GitHub (it's a
binary file, so double check it's really there and not empty).

## If you ever change the CSV file

The website uses the already-trained model in `model_artifacts.pkl`,
so changing the CSV alone does nothing by itself. To retrain:

```
python train_model.py
```

This creates a new `model_artifacts.pkl`. Then push that updated file
to GitHub, and Railway will redeploy automatically.
