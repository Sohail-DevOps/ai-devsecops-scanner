import json                                        # read the scan summary file
import os                                          # read the PORT setting
from pathlib import Path                           # build file paths safely

from flask import Flask, jsonify, render_template  # web tools

app = Flask(__name__)                              # create the web app

# Where the pipeline puts the last scan result inside the image
DATA_FILE = Path(__file__).parent / "data" / "summary.json"

# Cards shown in the "tools" section: name, what it does, accent color
TOOLS = [
    {"name": "Gitleaks", "text": "Hunts for passwords and keys hidden in code", "color": "#f59e0b"},
    {"name": "Bandit", "text": "Checks Python code for risky patterns", "color": "#ef4444"},
    {"name": "pip-audit", "text": "Checks libraries for known security holes", "color": "#a78bfa"},
    {"name": "Trivy", "text": "Scans the Docker image for vulnerabilities", "color": "#38bdf8"},
    {"name": "Gemini AI", "text": "Explains every problem in simple words", "color": "#22c55e"},
]

# Steps shown in the pipeline flow: number, title, short text
STEPS = [
    ("1", "Push", "Code is pushed to GitHub"),
    ("2", "Test", "Automatic tests check the app"),
    ("3", "Scan", "4 tools hunt for problems"),
    ("4", "Explain", "AI explains each problem"),
    ("5", "Gate", "HIGH risks block the deploy"),
    ("6", "Deploy", "Safe code goes live"),
]


def load_summary():
    """Read the last scan result saved by the pipeline, or return None."""
    try:                                           # the file may not exist (for example on a laptop)
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    except (OSError, ValueError):                  # missing or broken file
        return None                                # the page then shows "no scan data yet"


@app.route("/")
def home():
    # Fill the HTML template with the scan summary, tools and steps
    return render_template("index.html", summary=load_summary(), tools=TOOLS, steps=STEPS)


@app.route("/api/summary")
def api_summary():
    # The same scan data as JSON, handy for demos
    return jsonify(load_summary() or {"gate": "UNKNOWN"})


@app.route("/health")
def health():
    return jsonify(status="healthy")               # used by the live status light and the pipeline


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)))   # local run only
