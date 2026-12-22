# AI DevSecOps Scanner

[![Pipeline](https://github.com/Sohail-DevOps/ai-devsecops-scanner/actions/workflows/devsecops.yml/badge.svg)](https://github.com/Sohail-DevOps/ai-devsecops-scanner/actions/workflows/devsecops.yml)
![Docker pulls](https://img.shields.io/docker/pulls/DOCKERHUB_USER_HERE/ai-devsecops-scanner)

A CI/CD pipeline that **checks every code change for security problems, explains them in simple words with AI, and blocks unsafe code from going live.**

**Live demo:** RENDER_URL_HERE
(Free hosting: the first visit can take about a minute while the app wakes up.)

This README is also a **complete build guide**. Every command used to create this project is listed below, in order, with a comment on each line, so you can rebuild it from zero on your own laptop.

## Contents

1. [The idea in one minute](#the-idea-in-one-minute)
2. [What each tool checks](#what-each-tool-checks)
3. [What the live site shows](#what-the-live-site-shows)
4. [Quick start](#quick-start)
5. [Build it yourself, step by step](#build-it-yourself-step-by-step)
   - Part 0: Prepare your laptop
   - Part 1: Create the project and the app
   - Part 2: Docker
   - Part 3: Scanners and the AI explainer
   - Part 4: Choose a working Gemini model
   - Part 5: Git, SSH and GitHub
   - Part 6: Docker Hub and Render
   - Part 7: The pipeline
   - Part 8: Red-then-green demo
   - Part 9: Save the AI report as an example
6. [Sed in five minutes](#sed-in-five-minutes)
7. [Troubleshooting: every error I hit and how I fixed it](#troubleshooting-every-error-i-hit-and-how-i-fixed-it)
8. [What I learned](#what-i-learned)
9. [What you can learn from this project](#what-you-can-learn-from-this-project)
10. [Limitations and roadmap](#limitations-and-roadmap)

## The idea in one minute

Think of an airport. The code is the passenger. The scanners are the metal detectors. The AI is the officer who explains what beeped. The gate stays closed if something dangerous is found.

```mermaid
flowchart LR
  A[Push or pull request] --> B[Run tests]
  B --> C[Gitleaks, Bandit, pip-audit]
  C --> D[Build image and scan with Trivy]
  D --> E[Gemini explains the findings]
  E --> F{HIGH or CRITICAL found?}
  F -- yes --> G[Block the change and comment on the pull request]
  F -- no --> H[Push image to Docker Hub and deploy to Render]
```

## What each tool checks

| Tool | Looks for |
|---|---|
| Gitleaks | Passwords and API keys hidden in code |
| Bandit | Risky Python code, for example `shell=True` or weak hashes |
| pip-audit | Libraries with known security holes |
| Trivy | Vulnerabilities inside the Docker image |
| Gemini AI | Explains each finding in simple words and shows how to fix it |

**Gate rule:** the pipeline fails when it finds any secret, any Bandit HIGH issue, any vulnerable library, or any fixable Trivy HIGH or CRITICAL issue.

**The gate is decided by plain code, never by the AI.** The AI only explains. If the AI service is busy or unavailable, the report still lists every finding and the gate still works.

## What the live site shows

- A status light that checks the app's `/health` endpoint.
- The result of the **latest security scan**: PASS or FAIL, problems per tool, commit ID and scan time. The pipeline writes these numbers on every deploy.
- The **AI security reports**: the latest one, plus a saved example from a pull request that was blocked.
- The pipeline steps, the tools used, and a Docker command to run the same image yourself.

## Quick start

With Docker (the image is published by the pipeline):

```bash
# Download and run the published image, then open http://localhost:8000
docker run --rm -p 8000:8000 DOCKERHUB_USER_HERE/ai-devsecops-scanner:latest
```

From source (Linux, Mac, or Windows with WSL):

```bash
# Get the code
git clone https://github.com/Sohail-DevOps/ai-devsecops-scanner.git
cd ai-devsecops-scanner

# Create a private Python environment and install the tools
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r app/requirements.txt bandit pip-audit requests pytest

# Run the tests
python -m pytest -q

# Run all scanners locally (needs Docker, Gitleaks and Trivy installed; see Part 0)
export GEMINI_API_KEY="your-key"
bash scripts/scan_local.sh
```

## Build it yourself, step by step

Conventions used below:

- Run commands in a **Linux terminal** (Ubuntu or Kali in WSL on Windows, or a normal Linux or Mac terminal). Prompts that end with `PS D:\...>` are PowerShell, not Linux.
- A line starting with `#` is a comment. The terminal ignores it, so you can paste the whole block.
- **Paste one block at a time.** After every file you create with `cat > file <<'EOF'`, check it with `cat file` and `grep -n "EOF" file` (the grep must print nothing).

<details>
<summary><strong>Part 0: Prepare your laptop (one time)</strong></summary>

**Windows only: install WSL**, in PowerShell as Administrator:

```powershell
# Install the Linux layer (WSL) and a default Ubuntu; restart Windows afterwards
wsl --install

# After the restart, list your Linux distributions and their WSL version (should say 2)
wsl -l -v
```

Install **Docker Desktop**, then open Settings, Resources, WSL integration and switch it on for your distribution. Always work in the Linux terminal, never in PowerShell, for the commands below.

Install the basic tools inside Linux:

```bash
# Refresh the list of available packages
sudo apt update

# Install git, python (with venv and pip), curl and unzip
sudo apt install -y git python3 python3-venv python3-pip curl unzip

# Check Docker can talk to its engine (a hello message means it works)
docker run --rm hello-world
```

Install **Gitleaks** (secret finder):

```bash
# Download the program, unpack only the gitleaks file from the archive
curl -sSL https://github.com/gitleaks/gitleaks/releases/download/v8.18.4/gitleaks_8.18.4_linux_x64.tar.gz | tar -xz gitleaks

# Move it to a folder the terminal searches for commands
sudo mv gitleaks /usr/local/bin/

# Check it works (prints a version number)
gitleaks version
```

Install **Trivy** (image scanner). Old versions get removed upstream, so verify before pinning:

```bash
# -f makes curl fail loudly on a 404; -L follows redirects; -o saves to a file
curl -fL -o /tmp/trivy.tar.gz https://github.com/aquasecurity/trivy/releases/download/v0.77.0/trivy_0.77.0_Linux-64bit.tar.gz

# Unpack only the trivy program into /tmp
tar -xzf /tmp/trivy.tar.gz -C /tmp trivy

# Move it to a folder the terminal searches for commands
sudo mv /tmp/trivy /usr/local/bin/

# Check it works
trivy --version
```

**Mac:** `brew install gitleaks trivy` instead of the two downloads above.

</details>

<details>
<summary><strong>Part 1: Create the project and the app</strong></summary>

**Step 1: folders and Python environment**

```bash
# Create the project folder and go into it
mkdir ai-devsecops-scanner && cd ai-devsecops-scanner

# Create the sub-folders (-p means: no error if they already exist)
mkdir -p app/templates app/examples tests scripts .github/workflows docs

# An empty file that tells Python "app" is a package
touch app/__init__.py

# Create a private Python environment named .venv
python3 -m venv .venv

# Switch it on (your prompt now starts with (.venv))
source .venv/bin/activate
```

Always install packages with `python -m pip` (not plain `pip`). It uses the pip of the active environment and avoids the "externally-managed-environment" error on Debian and Kali.

**Step 2: requirements**

```bash
# List the libraries the app needs (>= means "this version or newer")
cat > app/requirements.txt <<'EOF'
Flask>=3.1.0
gunicorn>=23.0.0
EOF

# Install them plus the security tools and the test runner
python -m pip install -r app/requirements.txt bandit pip-audit requests pytest
```

**Step 3: the web app**

```bash
cat > app/main.py <<'EOF'
import json                                        # read the scan summary file
import os                                          # read the PORT setting
from pathlib import Path                           # build file paths safely

from flask import Flask, jsonify, render_template  # web tools

app = Flask(__name__)                              # create the web app

BASE = Path(__file__).parent                       # the folder this file lives in
DATA_DIR = BASE / "data"                           # filled by the pipeline at deploy time
EXAMPLES_DIR = BASE / "examples"                   # reports saved in git as examples
DOCKER_IMAGE = "DOCKERHUB_USER_HERE/ai-devsecops-scanner"   # your Docker Hub image name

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


def read_text(path):
    """Return the text of a file, or None if it does not exist."""
    try:
        return path.read_text(encoding="utf-8")
    except OSError:
        return None


def load_summary():
    """Read the last scan result saved by the pipeline, or None."""
    text = read_text(DATA_DIR / "summary.json")
    try:
        return json.loads(text) if text else None
    except ValueError:                              # broken JSON
        return None


def load_examples():
    """List the example reports as (title, text) pairs."""
    items = []
    if EXAMPLES_DIR.is_dir():
        for path in sorted(EXAMPLES_DIR.glob("*.md")):      # every .md file in app/examples
            text = read_text(path)
            if text:
                items.append((path.stem.replace("-", " ").capitalize(), text))
    return items


@app.route("/")
def home():
    # Fill the HTML template with all the data
    return render_template(
        "index.html",
        summary=load_summary(),
        latest_report=read_text(DATA_DIR / "ai_report.md"),
        examples=load_examples(),
        docker_image=DOCKER_IMAGE,
        tools=TOOLS,
        steps=STEPS,
    )


@app.route("/api/summary")
def api_summary():
    return jsonify(load_summary() or {"gate": "UNKNOWN"})   # same data as JSON


@app.route("/health")
def health():
    return jsonify(status="healthy")                # used by the status light and the pipeline


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)))   # local run only
EOF

# This must print nothing (a line here means stray text got into the file)
grep -n "EOF" app/main.py
```

**Step 4: the page design**

```bash
cat > app/templates/index.html <<'EOF'
<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>AI DevSecOps Scanner</title>
  <style>
    /* Colors in one place: change them here to restyle the whole page */
    :root { --bg:#0b1020; --card:#141b34; --text:#e8ecff; --muted:#9aa4c7;
            --green:#22c55e; --red:#ef4444; --blue:#38bdf8; --purple:#a78bfa; --amber:#f59e0b; }
    * { box-sizing: border-box; }

    /* Page background: dark blue with two colored glows */
    body { margin:0; color:var(--text); line-height:1.6;
           font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
           background: radial-gradient(1000px 500px at 5% -10%, #3a2380 0%, transparent 60%),
                       radial-gradient(900px 500px at 100% 0%, #0b4a6e 0%, transparent 55%), var(--bg); }
    .wrap { max-width:1000px; margin:0 auto; padding:36px 20px 70px; }

    /* Title with a rainbow gradient */
    h1 { font-size:clamp(2rem,6vw,3.4rem); margin:10px 0 6px;
         background:linear-gradient(90deg,var(--blue),var(--purple),#f472b6);
         -webkit-background-clip:text; background-clip:text; color:transparent; }
    .sub { color:var(--muted); font-size:1.1rem; max-width:680px; }
    h2 { margin:44px 0 14px; font-size:1.4rem; }

    /* Small round status label */
    .pill { display:inline-flex; align-items:center; gap:8px; padding:6px 14px; border-radius:999px;
            background:#1c2547; font-size:.9rem; }
    .dot { width:10px; height:10px; border-radius:50%; background:var(--amber); }
    .dot.on { background:var(--green); box-shadow:0 0 10px var(--green); }
    .dot.off { background:var(--red); }

    /* Cards and grids */
    .card { background:var(--card); border:1px solid #232c55; border-radius:16px; padding:20px; }
    .grid { display:grid; gap:14px; grid-template-columns:repeat(auto-fit,minmax(200px,1fr)); }

    /* Big PASS / FAIL badge */
    .gate { display:flex; flex-wrap:wrap; align-items:center; gap:20px; }
    .badge { font-size:2rem; font-weight:800; padding:10px 26px; border-radius:14px; }
    .badge.pass { background:#10341f; color:var(--green); border:2px solid var(--green); }
    .badge.fail { background:#3a1414; color:var(--red); border:2px solid var(--red); }
    .meta { color:var(--muted); font-size:.95rem; }

    /* Number cards, one color per tool */
    .stat { border-top:4px solid var(--c); }
    .stat .n { font-size:2.2rem; font-weight:800; color:var(--c); }
    .muted { color:var(--muted); }

    /* Pipeline steps */
    .step { text-align:center; }
    .step .num { width:38px; height:38px; margin:0 auto 8px; border-radius:50%;
                 background:linear-gradient(135deg,var(--blue),var(--purple));
                 display:grid; place-items:center; font-weight:800; color:#0b1020; }

    a { color:var(--blue); }

    /* Rendered report (markdown) styles */
    .md h1, .md h2, .md h3 { margin:14px 0 6px; font-size:1.1rem; }
    .md table { border-collapse:collapse; width:100%; margin:10px 0; }
    .md th, .md td { border:1px solid #232c55; padding:6px 10px; text-align:left; }
    .md code { background:#0b1020; border-radius:6px; padding:1px 6px; }
    .md pre, pre.cmd, pre.md-src { background:#0b1020; border-radius:8px; padding:12px;
                                   overflow-x:auto; white-space:pre-wrap; }

    footer { margin-top:50px; color:var(--muted); text-align:center; font-size:.9rem; }
  </style>
</head>
<body>
<div class="wrap">

  <!-- Hero: title, one-line promise, live status -->
  <span class="pill"><span id="dot" class="dot"></span><span id="live">Checking status...</span></span>
  <h1>AI DevSecOps Scanner</h1>
  <p class="sub">Every code push is checked for hidden secrets, risky code, weak libraries and
     image problems. An AI then explains each problem in simple words, and unsafe code never goes live.</p>

  <!-- Last security scan result, written by the pipeline -->
  <h2>Latest security scan</h2>
  {% if summary %}
  <div class="card gate">
    <div class="badge {{ 'pass' if summary.gate == 'PASS' else 'fail' }}">{{ summary.gate }}</div>
    <div>
      <div><strong>{{ summary.total }}</strong> problems found</div>
      <div class="meta">Commit {{ summary.commit }} &middot; scanned {{ summary.scanned_at }}</div>
    </div>
  </div>
  <div class="grid" style="margin-top:14px">
    {% set colors = {'Gitleaks':'#f59e0b','Bandit':'#ef4444','pip-audit':'#a78bfa','Trivy':'#38bdf8'} %}
    {% for tool, n in summary.counts.items() %}
    <div class="card stat" style="--c: {{ colors.get(tool, '#38bdf8') }}">
      <div class="n">{{ n }}</div><div>{{ tool }}</div>
    </div>
    {% endfor %}
  </div>
  {% else %}
  <div class="card muted">No scan data yet. It appears after the next deploy from the pipeline.</div>
  {% endif %}

  <!-- AI security reports -->
  <h2>AI security reports</h2>
  {% if latest_report %}
  <div class="card"><strong>Latest scan</strong>
    <span class="muted">(created by the most recent deploy)</span>
    <pre class="md-src">{{ latest_report }}</pre></div>
  {% endif %}
  {% for title, text in examples %}
  <div class="card" style="margin-top:14px"><strong>Example: {{ title }}</strong>
    <span class="muted">(a real report from a pull request that was blocked)</span>
    <pre class="md-src">{{ text }}</pre></div>
  {% endfor %}
  {% if not latest_report and not examples %}
  <div class="card muted">No reports yet.</div>
  {% endif %}

  <!-- Docker Hub -->
  <h2>Run it yourself</h2>
  <div class="card">
    <div class="muted">The same image the pipeline builds is published on Docker Hub:</div>
    <pre class="cmd">docker run --rm -p 8000:8000 {{ docker_image }}:latest</pre>
    <a href="https://hub.docker.com/r/{{ docker_image }}">View on Docker Hub</a>
  </div>

  <!-- Pipeline flow -->
  <h2>How the pipeline protects the app</h2>
  <div class="grid">
    {% for num, title, text in steps %}
    <div class="card step"><div class="num">{{ num }}</div><strong>{{ title }}</strong>
      <div class="muted">{{ text }}</div></div>
    {% endfor %}
  </div>

  <!-- Tools -->
  <h2>Tools used</h2>
  <div class="grid">
    {% for t in tools %}
    <div class="card stat" style="--c: {{ t.color }}"><strong>{{ t.name }}</strong>
      <div class="muted">{{ t.text }}</div></div>
    {% endfor %}
  </div>

  <footer>
    Built by Sohail Abbas &middot;
    <a href="https://github.com/Sohail-DevOps/ai-devsecops-scanner">View the code on GitHub</a>
  </footer>
</div>

<script src="https://cdn.jsdelivr.net/npm/marked@12.0.2/marked.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/dompurify@3.1.6/dist/purify.min.js"></script>
<script>
  /* Turn each raw report into formatted HTML (sanitized, so it is safe). If the libraries fail to load, the plain text stays. */
  if (window.marked && window.DOMPurify) {
    document.querySelectorAll('pre.md-src').forEach(function (pre) {
      var box = document.createElement('div');
      box.className = 'md';
      box.innerHTML = DOMPurify.sanitize(marked.parse(pre.textContent));
      pre.replaceWith(box);
    });
  }
</script>
<script>
  /* Ask the app if it is healthy and turn the status light green or red */
  fetch('/health').then(function (r) { return r.json(); }).then(function (d) {
    document.getElementById('live').textContent = 'Online: ' + d.status;
    document.getElementById('dot').className = 'dot on';
  }).catch(function () {
    document.getElementById('live').textContent = 'Offline';
    document.getElementById('dot').className = 'dot off';
  });
</script>
</body>
</html>
EOF

# This must print nothing
grep -n "EOF" app/templates/index.html
```

**Step 5: tests**

```bash
cat > tests/test_app.py <<'EOF'
from app.main import app


def test_health():
    # The health endpoint must answer 200 and say "healthy"
    client = app.test_client()
    response = client.get("/health")
    assert response.status_code == 200
    assert response.get_json()["status"] == "healthy"


def test_home_page():
    # The home page must load and contain the title
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"AI DevSecOps Scanner" in response.data
EOF

# Run the tests (-q = quiet). You want: 2 passed
python -m pytest -q
```

`no tests ran` (exit code 5) means pytest found no `test_*.py` file. Check that `tests/test_app.py` exists and is committed.

**Step 6: helper files**

```bash
# Files git must never track
cat > .gitignore <<'EOF'
.venv/
__pycache__/
reports/
.env
.pytest_cache/
app/data/
EOF

# Files Docker must not copy into the image
cat > .dockerignore <<'EOF'
.venv
.git
reports
tests
docs
scan-reports
EOF

# Gitleaks settings: use all default rules, but skip folders that hold libraries or scan output
cat > .gitleaks.toml <<'EOF'
[extend]
useDefault = true

[allowlist]
paths = [
  '''\.venv/''',
  '''reports/''',
]
EOF
```

**Step 7: run the app locally**

```bash
# Start the app on http://localhost:5000 (stop it with Ctrl+C)
python -m app.main
```

</details>

<details>
<summary><strong>Part 2: Docker</strong></summary>

```bash
# Dockerfile: a small image that runs as a normal user and has no package installer
cat > Dockerfile <<'EOF'
# Base image: small Debian with Python 3.11
FROM python:3.11-slim
# Do not write .pyc files; print logs immediately
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
# Work inside /srv
WORKDIR /srv
# Upgrade pip and force a safe setuptools version
RUN pip install --no-cache-dir --upgrade pip "setuptools>=78.1.1"
# Copy only the requirements first, so Docker can cache the next layer
COPY app/requirements.txt app/requirements.txt
# Install the app's libraries
RUN pip install --no-cache-dir -r app/requirements.txt
# Remove pip, setuptools and wheel: the running app does not need an installer (smaller, safer image)
RUN pip uninstall -y pip setuptools wheel
# Copy the app code
COPY app/ app/
# Create a normal user and run as it (not as root)
RUN useradd --create-home appuser
USER appuser
# Document the port
EXPOSE 8000
# Start the web server; "exec" lets it receive stop signals; PORT is set by hosts like Render
CMD ["sh", "-c", "exec gunicorn --bind 0.0.0.0:${PORT:-8000} app.main:app"]
EOF

# Build the image and tag it "local"
docker build -t ai-devsecops-scanner:local .

# Run it, then open http://localhost:8000/health (Ctrl+C stops it)
docker run --rm -p 8000:8000 ai-devsecops-scanner:local
```

`docker run` keeps the terminal busy while the server runs. That is normal, not a hang. Use `docker run -d --name demo ...` to run in the background, `docker logs demo` to see output, and `docker stop demo` to stop.

</details>

<details>
<summary><strong>Part 3: Scanners and the AI explainer</strong></summary>

**The AI explainer script** reads the scanner reports, asks Gemini to explain them, decides PASS or FAIL with plain code, and writes the report files:

```bash
cat > scripts/ai_explain.py <<'EOF'
"""Read scanner reports, ask Gemini to explain them, write reports/ai_report.md."""
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

REPORTS = Path("reports")                                       # where scanner outputs live
MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-lite-latest")   # preferred model
API_KEY = os.environ.get("GEMINI_API_KEY")                      # read from the environment, never from code


def load(name):
    """Read one JSON report file; return None if it is missing, empty or broken."""
    path = REPORTS / name
    if not path.exists() or path.stat().st_size == 0:
        return None
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (ValueError, OSError) as err:
        print(f"WARNING: could not read {name}: {err}")
        return None


def collect():
    """Turn the four scanner reports into one simple list of findings."""
    findings = []

    for item in load("gitleaks.json") or []:                    # secrets
        findings.append({
            "tool": "Gitleaks",
            "severity": "HIGH",
            "title": item.get("Description", "Secret found"),
            "where": f'{item.get("File")}:{item.get("StartLine")}',
            "detail": "A secret value was found in the code.",
        })

    bandit = load("bandit.json") or {}                          # risky code
    for item in bandit.get("results", []):
        findings.append({
            "tool": "Bandit",
            "severity": item["issue_severity"],
            "title": f'{item["test_id"]} {item["test_name"]}',
            "where": f'{item["filename"]}:{item["line_number"]}',
            "detail": item["issue_text"],
        })

    audit = load("pip-audit.json") or {}                        # vulnerable libraries
    for dep in audit.get("dependencies", []):
        for vuln in dep.get("vulns", []):
            fixes = ", ".join(vuln.get("fix_versions", [])) or "none yet"
            findings.append({
                "tool": "pip-audit",
                "severity": "HIGH",
                "title": f'{dep["name"]} {dep["version"]} - {vuln["id"]}',
                "where": "app/requirements.txt",
                "detail": f"Fixed in versions: {fixes}",
            })

    trivy = load("trivy.json") or {}                            # image vulnerabilities
    for result in trivy.get("Results", []):
        for vuln in result.get("Vulnerabilities") or []:
            findings.append({
                "tool": "Trivy",
                "severity": vuln.get("Severity", "UNKNOWN"),
                "title": f'{vuln["VulnerabilityID"]} in {vuln["PkgName"]} {vuln["InstalledVersion"]}',
                "where": result.get("Target", ""),
                "detail": f'Fixed in: {vuln.get("FixedVersion", "n/a")}',
            })

    return findings


def should_fail(findings):
    """The gate rule: any HIGH or CRITICAL finding blocks the deploy. The AI plays no part here."""
    return any(f["severity"].upper() in ("HIGH", "CRITICAL") for f in findings)


# Models to try, in order (duplicates removed, order kept)
MODELS = list(dict.fromkeys([MODEL, "gemini-flash-lite-latest", "gemini-flash-latest", "gemini-3.5-flash"]))
RETRY_CODES = (429, 500, 502, 503, 504)     # "busy" or "try again" answers from Google


def ask_gemini(findings):
    """Ask Gemini to explain the findings. Retries when busy and falls back to other models."""
    prompt = (
        "You are a friendly security teacher. Below are findings from an automated scan.\n"
        "Explain in very simple words, grouped by problem: "
        "1) what the problem is, 2) why it is dangerous, "
        "3) exactly how to fix it, with a short code or command example.\n"
        "End with a risk score from 1 to 10 and a one-line verdict.\n"
        "Use short markdown. Do not invent findings.\n\n"
        + json.dumps(findings[:25], indent=2)
    )
    last_error = "no model tried"
    for model in MODELS:                                        # go through the models one by one
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        for attempt in range(3):                                # up to 3 tries per model
            response = requests.post(
                url,
                headers={"x-goog-api-key": API_KEY, "Content-Type": "application/json"},
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=60,
            )
            if response.status_code == 200:                     # success: join all text parts of the answer
                parts = response.json()["candidates"][0]["content"]["parts"]
                return "".join(part.get("text", "") for part in parts)
            last_error = f"{model}: HTTP {response.status_code}"
            if response.status_code in RETRY_CODES:             # Google is busy: wait, then try again
                time.sleep(3 * (attempt + 1))                   # waits 3, 6, 9 seconds
                continue
            break                                               # 404 or similar: try the next model
    raise RuntimeError(last_error)                              # every model failed


def main():
    REPORTS.mkdir(exist_ok=True)
    findings = collect()
    failed = should_fail(findings)

    counts = {}                                                 # findings per tool
    for f in findings:
        counts[f["tool"]] = counts.get(f["tool"], 0) + 1

    lines = [
        "# AI DevSecOps Report",
        "",
        f"**Security gate:** {'FAIL - deploy blocked' if failed else 'PASS'}",
        "",
        "| Tool | Findings |",
        "|---|---|",
    ]
    for tool in ["Gitleaks", "Bandit", "pip-audit", "Trivy"]:
        lines.append(f"| {tool} | {counts.get(tool, 0)} |")

    if findings:
        if not API_KEY:
            explanation = "GEMINI_API_KEY is not set, so the AI explanation was skipped."
        else:
            try:
                explanation = ask_gemini(findings)
            except Exception as err:                            # the AI must never break the pipeline
                explanation = f"AI explanation failed ({err}). Raw findings are listed below."
        lines += ["", "## AI explanation", "", explanation, "", "## Raw findings", ""]
        lines += [f"- [{f['severity']}] {f['tool']}: {f['title']} ({f['where']})" for f in findings]
    else:
        lines += ["", "No problems found. Safe to deploy."]

    (REPORTS / "ai_report.md").write_text("\n".join(lines), encoding="utf-8")        # human-readable report
    (REPORTS / "gate.txt").write_text("FAIL" if failed else "PASS", encoding="utf-8")  # read by the pipeline gate
    summary = {                                                 # small file shown on the live site
        "gate": "FAIL" if failed else "PASS",
        "total": len(findings),
        "counts": {t: counts.get(t, 0) for t in ["Gitleaks", "Bandit", "pip-audit", "Trivy"]},
        "commit": os.environ.get("GITHUB_SHA", "local")[:7],
        "scanned_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
    }
    (REPORTS / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Gate: {'FAIL' if failed else 'PASS'} | findings: {len(findings)}")


if __name__ == "__main__":
    main()
EOF

# Check the file is valid Python (prints nothing if OK)
python -m py_compile scripts/ai_explain.py

# This must print nothing
grep -n "EOF" scripts/ai_explain.py
```

**The local scan script** runs all five checks on your laptop:

```bash
cat > scripts/scan_local.sh <<'EOF'
#!/usr/bin/env bash
set -u
# Switch on the Python environment if it is not active yet
if [ -z "${VIRTUAL_ENV:-}" ] && [ -f .venv/bin/activate ]; then source .venv/bin/activate; fi
mkdir -p reports

echo "1/5 Gitleaks (secrets)"
gitleaks detect --no-git --source . --config .gitleaks.toml --redact \
  --report-format json --report-path reports/gitleaks.json --exit-code 0 --no-banner

echo "2/5 Bandit (code problems)"
bandit -r app -f json -o reports/bandit.json -q || true

echo "3/5 pip-audit (library problems)"
pip-audit -r app/requirements.txt -f json -o reports/pip-audit.json || true

echo "4/5 Docker build + Trivy (image problems)"
docker build -t ai-devsecops-scanner:local .
trivy image --format json --output reports/trivy.json \
  --severity HIGH,CRITICAL --ignore-unfixed ai-devsecops-scanner:local

echo "5/5 AI explanation"
python scripts/ai_explain.py
echo
cat reports/ai_report.md
EOF
```

What the flags mean: `--no-git` scans the files, not the git history. `--redact` hides secret values in the report. `--exit-code 0` and `|| true` mean "do not stop, just record findings" (the gate decides later). `--ignore-unfixed` skips issues that have no fix yet.

</details>

<details>
<summary><strong>Part 4: Choose a working Gemini model</strong></summary>

Get a free API key in Google AI Studio. Model names change over time, so check which ones your key can use:

```bash
# Set the key for this terminal only (never write it into a file)
export GEMINI_API_KEY="paste-your-key-here"

# Prints "key is set" if the variable has a value
echo ${GEMINI_API_KEY:+key is set}

# Download the list of models your key can use
curl -s -H "x-goog-api-key: $GEMINI_API_KEY" \
  "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200" \
  -o /tmp/models.json

# Print only the models that can write text
python - <<'PY'
import json                                                    # tool to read JSON
models = json.load(open("/tmp/models.json")).get("models", [])  # load the list
for m in models:                                               # go through every model
    if "generateContent" in m.get("supportedGenerationMethods", []):   # can it answer prompts?
        print(m["name"])                                       # print its name
PY

# Test candidates: HTTP 200 = works, 404 = model not available, 429/503 = busy or quota (try later)
for m in gemini-flash-lite-latest gemini-flash-latest gemini-3.5-flash; do
  code=$(curl -s -o /tmp/out.json -w "%{http_code}" \
    -H "x-goog-api-key: $GEMINI_API_KEY" -H "Content-Type: application/json" \
    -d '{"contents":[{"parts":[{"text":"Say OK in one word"}]}]}' \
    "https://generativelanguage.googleapis.com/v1beta/models/$m:generateContent")
  echo "$m -> HTTP $code"
done
```

If the best model is different on your account, change the default in `scripts/ai_explain.py`, or set `GEMINI_MODEL` as an environment variable. The script already retries on busy answers and falls back to other models.

Test the explainer on one made-up finding:

```bash
# Load the script as a module and ask Gemini to explain one fake finding
python - <<'PY'
import importlib.util                                           # tool to load a Python file by path
spec = importlib.util.spec_from_file_location("ai", "scripts/ai_explain.py")
ai = importlib.util.module_from_spec(spec)                      # create the module object
spec.loader.exec_module(ai)                                     # run the file so its functions exist
fake = [{"tool": "Bandit", "severity": "HIGH", "title": "B602 shell=True",
         "where": "app/x.py:5", "detail": "shell=True with user input is risky"}]
print(ai.ask_gemini(fake)[:400])                                # print the start of the answer
PY

# Run the full local scan; on a clean project it ends with "Gate: PASS | findings: 0"
bash scripts/scan_local.sh
```

</details>

<details>
<summary><strong>Part 5: Git, SSH and GitHub</strong></summary>

**Tell git who you are, and save the first commit**

```bash
# Your name and email appear on every commit
git config --global user.name "Your Name"
git config --global user.email "your-github-email@example.com"

# Turn the folder into a git repository and name the main branch "main"
git init
git branch -M main

# Stage everything not ignored, check it, and save the first commit
git add .
git status --short
git commit -m "Add Flask app, tests, Dockerfile and scan scripts"
```

**SSH key: log in to GitHub once, with no passwords or tokens afterwards**

```bash
# Create the SSH folder and lock it so only you can use it
mkdir -p ~/.ssh && chmod 700 ~/.ssh

# Generate a key pair (press Enter to accept the default file; a passphrase is optional)
ssh-keygen -t ed25519 -C "your-github-email@example.com"

# Print the PUBLIC key, copy the whole line
cat ~/.ssh/id_ed25519.pub
```
On GitHub: Settings, SSH and GPG keys, New SSH key, paste it. Never share the file without `.pub`.

```bash
# Test the connection (the first time, check GitHub's published fingerprint, then type yes)
ssh -T git@github.com
```
Success looks like: `Hi <username>! You've successfully authenticated`.

**Connect the repo and push.** Create an empty repo on GitHub first (no README, no .gitignore):

```bash
# Point "origin" at your GitHub repo using the SSH address
git remote add origin git@github.com:Sohail-DevOps/ai-devsecops-scanner.git

# See the addresses git knows (both lines should start with git@github.com)
git remote -v

# Send main to GitHub and remember the pairing
git push -u origin main
```

If you already have an https remote, switch it with `git remote set-url origin git@github.com:Sohail-DevOps/ai-devsecops-scanner.git`.

**The branch and pull request routine (used for every change)**

```bash
# Start from the latest main
git switch main
git pull origin main

# Create a branch for the change and switch to it
git switch -c feature/my-change

# ... edit files ...

# See what changed, then stage and save only what you mean to
git status --short
git diff
git add path/to/file
git commit -m "Describe the change"

# Send the branch (pipelines run on the pull request; only main deploys)
git push -u origin feature/my-change
```
Then open a pull request on GitHub, wait for green checks, and merge.

**If a push is rejected (`non-fast-forward`)**: GitHub has a commit you don't have.

```bash
# Download GitHub's commits without changing your files
git fetch origin

# Combine GitHub's main with yours
git pull origin main --allow-unrelated-histories --no-rebase
```

**If git reports a merge conflict**: open the file, and keep what both sides need. Delete the three marker lines.

```bash
# Find leftover markers in the whole project (must print nothing when you are done)
grep -rn -E "^(<<<<<<<|=======|>>>>>>>)" . --exclude-dir=.venv --exclude-dir=.git

# Check every Python file is still valid, then run the tests
python -m py_compile scripts/ai_explain.py app/main.py
python -m pytest -q

# Finish the merge
git add scripts/ai_explain.py
git commit -m "Resolve merge conflict"
```
Never use `git push --force` to get past a rejection.

</details>

<details>
<summary><strong>Part 6: Docker Hub and Render</strong></summary>

**Docker Hub.** Create a public repository named `ai-devsecops-scanner`, and an access token (Account settings, Security, New access token). Then publish a first image by hand, so Render has something to pull:

```bash
# Log in (type your Docker Hub username, paste the TOKEN as the password)
docker login -u YOUR_DOCKERHUB_USERNAME

# Give the local image its Docker Hub name
docker tag ai-devsecops-scanner:local YOUR_DOCKERHUB_USERNAME/ai-devsecops-scanner:latest

# Upload it
docker push YOUR_DOCKERHUB_USERNAME/ai-devsecops-scanner:latest
```

**Render.** The pipeline builds and scans the image, publishes it to Docker Hub, then tells Render to pull and run **that image**. This way the live site always shows the scan result that was saved into the image.

1. Render dashboard: New, Web Service, **Existing Image**.
2. Image URL: `docker.io/YOUR_DOCKERHUB_USERNAME/ai-devsecops-scanner:latest`. Instance type: Free.
3. After it is created, open Settings and copy the **Deploy Hook** URL. Treat it like a password.

Render documents that you can deploy a specific tag by adding the `imgURL` parameter (URL-encoded) to the deploy hook URL, and that everything except the tag must match the service's own image URL.

**GitHub secrets** (repo, Settings, Secrets and variables, Actions, New repository secret):

| Name | Value |
|---|---|
| `GEMINI_API_KEY` | your Gemini key |
| `DOCKERHUB_USERNAME` | your Docker Hub username |
| `DOCKERHUB_TOKEN` | the Docker Hub access token |
| `RENDER_DEPLOY_HOOK` | the deploy hook URL |

No secret is stored in the code. Add them under **Secrets**, not Variables, and in the right repo.

**Free tier notes:** a free Render service sleeps after about 15 minutes idle and takes about a minute to wake. Free instance hours are shared by every free service in the same workspace, so do not ping several services around the clock.

</details>

<details>
<summary><strong>Part 7: The pipeline</strong></summary>

```bash
cat > .github/workflows/devsecops.yml <<'EOF'
name: AI DevSecOps Pipeline

on:
  push:
    branches: [main]          # run on every push to main
  pull_request:
    branches: [main]          # and on every pull request into main

permissions:
  contents: read
  pull-requests: write        # needed to comment on pull requests

jobs:
  security-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4          # download the code

      - uses: actions/setup-python@v5      # install Python 3.11
        with:
          python-version: "3.11"

      - name: Install Python tools
        run: pip install -r app/requirements.txt bandit pip-audit requests pytest

      - name: Run tests
        run: python -m pytest -q

      - name: Install Gitleaks and Trivy
        run: |
          curl -sSL https://github.com/gitleaks/gitleaks/releases/download/v8.18.4/gitleaks_8.18.4_linux_x64.tar.gz | tar -xz gitleaks
          sudo mv gitleaks /usr/local/bin/
          curl -sfL https://raw.githubusercontent.com/aquasecurity/trivy/main/contrib/install.sh | sudo sh -s -- -b /usr/local/bin v0.77.0
          trivy --version
          gitleaks version

      - name: Scan for secrets (Gitleaks)
        run: |
          mkdir -p reports
          gitleaks detect --no-git --source . --config .gitleaks.toml --redact \
            --report-format json --report-path reports/gitleaks.json --exit-code 0 --no-banner

      - name: Scan code (Bandit)
        run: bandit -r app -f json -o reports/bandit.json -q || true

      - name: Scan libraries (pip-audit)
        run: pip-audit -r app/requirements.txt -f json -o reports/pip-audit.json || true

      - name: Build image and scan it (Trivy)
        run: |
          docker build -t ai-devsecops-scanner:scan .
          trivy image --format json --output reports/trivy.json \
            --severity HIGH,CRITICAL --ignore-unfixed ai-devsecops-scanner:scan

      - name: AI explanation
        env:
          GEMINI_API_KEY: ${{ secrets.GEMINI_API_KEY }}
        run: python scripts/ai_explain.py

      - name: Show report on the run page
        if: always()
        run: cat reports/ai_report.md >> "$GITHUB_STEP_SUMMARY" || echo "No report was created. Check the first failed step above."

      - name: Save reports
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: security-reports
          path: reports/

      - name: Comment on pull request
        if: always() && github.event_name == 'pull_request'
        uses: actions/github-script@v7
        with:
          script: |
            const fs = require('fs');
            const body = fs.readFileSync('reports/ai_report.md', 'utf8');
            await github.rest.issues.createComment({
              owner: context.repo.owner,
              repo: context.repo.repo,
              issue_number: context.issue.number,
              body: body,
            });

      - name: Security gate
        run: |
          if grep -q FAIL reports/gate.txt; then
            echo "Security gate FAILED: HIGH or CRITICAL problems found"
            exit 1
          fi
          echo "Security gate passed"

  deploy:
    needs: security-scan                  # only starts if the scan job passed
    if: github.ref == 'refs/heads/main' && github.event_name == 'push'   # only for pushes to main
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - uses: actions/download-artifact@v4       # get the reports made by the scan job
        with:
          name: security-reports
          path: scan-reports

      - name: Add scan results to the app
        run: |
          mkdir -p app/data
          cp scan-reports/summary.json app/data/ || echo "no summary found"
          cp scan-reports/ai_report.md app/data/ || echo "no report found"

      - uses: docker/login-action@v3
        with:
          username: ${{ secrets.DOCKERHUB_USERNAME }}
          password: ${{ secrets.DOCKERHUB_TOKEN }}

      - uses: docker/build-push-action@v6        # build the image and push it to Docker Hub
        with:
          context: .
          push: true
          tags: |
            ${{ secrets.DOCKERHUB_USERNAME }}/ai-devsecops-scanner:latest
            ${{ secrets.DOCKERHUB_USERNAME }}/ai-devsecops-scanner:${{ github.sha }}

      - name: Deploy this image on Render
        env:
          HOOK: ${{ secrets.RENDER_DEPLOY_HOOK }}
          IMAGE: docker.io/${{ secrets.DOCKERHUB_USERNAME }}/ai-devsecops-scanner:${{ github.sha }}
        run: |
          if [ -z "$HOOK" ]; then
            echo "RENDER_DEPLOY_HOOK secret is empty - add it in GitHub Settings > Secrets"
            exit 1
          fi
          ENCODED=$(python3 -c 'import os, urllib.parse; print(urllib.parse.quote(os.environ["IMAGE"], safe=""))')
          curl -fsS -X POST "${HOOK}&imgURL=${ENCODED}"
EOF

# This must print nothing; then check the file is valid YAML
grep -n "^EOF" .github/workflows/devsecops.yml
python -c "import yaml, sys; yaml.safe_load(open('.github/workflows/devsecops.yml')); print('YAML OK')"
```
If the YAML check says `No module named yaml`, run `python -m pip install pyyaml` first.

**Save and send it, using a branch:**

```bash
git switch -c ci/pipeline
git add .github/workflows/devsecops.yml
git commit -m "Add DevSecOps pipeline"
git push -u origin ci/pipeline
```
Open a pull request. The scan job runs on it. After merging, the deploy job runs on `main`.

**Where to find the AI report:** GitHub, Actions, open a run, Summary page (the report is shown there), and Artifacts, `security-reports` (a zip with `ai_report.md`, `summary.json` and the raw scanner files). On pull requests it is also posted as a comment. On a clean app it only says "No problems found", so the AI is called only when something is found.

**Make the gate real (optional):** Settings, Branches, Add rule for `main`, tick "Require status checks to pass", choose `security-scan`.

</details>

<details>
<summary><strong>Part 8: The red-then-green demo</strong></summary>

This breaks the pipeline on purpose, in a pull request only. Only `main` deploys, so the live site is never affected.

```bash
# Start from the latest main and create a throwaway branch
git switch main
git pull origin main
git switch -c demo/insecure-change

# Create a file with deliberately risky code (never imported by the app)
cat > app/risky_demo.py <<'EOF'
"""DEMO ONLY: deliberately insecure code to show the pipeline blocking it."""
import hashlib
import subprocess

from flask import Flask

API_SECRET_KEY = "x7Kp9Qz2Lm4Vb8Nc3Rt6Yw1Hd5Jf0Sa"  # FAKE key: a hardcoded secret


def ping(host):
    # Risk: user text goes straight into a shell command (command injection)
    return subprocess.check_output("ping -c 1 " + host, shell=True)


def weak_hash(value):
    # Risk: MD5 is a weak hash
    return hashlib.md5(value.encode()).hexdigest()


def run_debug(app: Flask):
    # Risk: debug mode on, listening on all network interfaces
    app.run(host="0.0.0.0", debug=True)
EOF

# Add an old library that has known security holes
echo "requests==2.19.1" >> app/requirements.txt

# Optional: see the problems on your laptop first (do not install the old library locally)
bandit -r app -lll || true
gitleaks detect --no-git --source . --config .gitleaks.toml --redact --no-banner || true

# Save and send the branch, then open a pull request
git add app/risky_demo.py app/requirements.txt
git commit -m "Demo: add insecure code and an old library"
git push -u origin demo/insecure-change
```

**What you should see:** the **Security gate** step turns **red**, the scan steps before it are green, the pull request gets an AI comment with the explanation, and the **deploy job does not run**. Take screenshots.

**Fix it ("rejoin the pipeline"):**

```bash
# Remove the insecure file; git rm also stages the deletion
git rm app/risky_demo.py

# Delete the old library line (d = delete lines matching the pattern)
sed -i '/^requests==2.19.1$/d' app/requirements.txt

# Confirm only Flask and gunicorn remain
cat app/requirements.txt

# Save and send the fix to the same pull request
git commit -am "Fix: remove insecure demo code and old library"
git push
```
The same pull request now shows **red first, then green**. Close it without merging, so the history stays as evidence, then `git switch main`.

Screenshots to add to this README: `docs/red-run.png`, `docs/ai-comment.png`, `docs/green-run.png`.

</details>

<details>
<summary><strong>Part 9: Save the AI report as an example on the live site</strong></summary>

Download the `security-reports` artifact of the **red** run (Actions, the run, Artifacts), then:

```bash
# Unzip it into a temporary folder (adjust the path to where your browser saved it)
unzip -o "/mnt/c/Users/YOUR_WINDOWS_NAME/Downloads/security-reports.zip" -d /tmp/security-reports

# Copy the report into the app as a named example
cp /tmp/security-reports/ai_report.md app/examples/blocked-pr-demo.md

# SAFETY: the fake key must not appear in the file. This must print nothing.
grep -n "x7Kp9" app/examples/blocked-pr-demo.md

# Read it once to check that it looks right
cat app/examples/blocked-pr-demo.md

# Save it through a pull request
git switch main && git pull origin main
git switch -c docs/example-report
git add app/examples/blocked-pr-demo.md
git commit -m "Add example AI report from a blocked pull request"
git push -u origin docs/example-report
```
If the fake key appears in the report, edit the file and replace it with `[REDACTED]` before committing. Otherwise Gitleaks will block your own pull request.

</details>

## Sed in five minutes

`sed` is a find-and-replace tool for text files. The shape to remember is `s | find | replace |`.

```bash
# Create a practice file
echo "I like apples and apples are red" > /tmp/demo.txt

# PREVIEW: no -i, so the file is NOT changed (only the first match on each line is replaced)
sed 's|apples|mangoes|' /tmp/demo.txt

# Replace ALL matches on each line with the g flag
sed 's|apples|mangoes|g' /tmp/demo.txt

# Edit the file itself, keeping a backup copy named demo.txt.bak
sed -i.bak 's|apples|mangoes|g' /tmp/demo.txt

# Compare backup and result (< is old, > is new)
diff /tmp/demo.txt.bak /tmp/demo.txt

# Append a new line after line 6 of a file (example: add a Dockerfile line)
sed -i '6a RUN echo hello' Dockerfile

# Delete every line that matches a pattern
sed -i '/^requests==2.19.1$/d' app/requirements.txt
```

Three rules: **preview first** (no `-i`), **make a backup** (`cp` or `-i.bak`), **verify** with `diff` or `grep`, because sed prints nothing when it succeeds.

## Troubleshooting: every error I hit and how I fixed it

| Problem | What it meant | Fix |
|---|---|---|
| `error: externally-managed-environment` when running `pip` | The system Python is protected on Debian and Kali | Use the venv and run `python -m pip install ...` |
| `basename: extra operand '-'` in the prompt | Spaces in the folder path confuse the prompt theme | Cosmetic; rename the folders without spaces (use `-`) |
| Pasted a bash block into PowerShell and got errors | PowerShell is not Linux | Run commands in the Linux terminal (`└─$` prompt), not `PS D:\...>` |
| `docker build` or `docker info` hangs, error mentions `docker.sock` | The Linux terminal cannot reach Docker Desktop's engine | Start Docker Desktop, enable WSL integration, run `wsl --shutdown` in PowerShell, retry. Test with `timeout 20 docker info` |
| Container crashes with `NameError: name 'EOFcat' is not defined` | Two heredoc blocks were pasted together, so the closing `EOF` and the next command ended up inside the file | Paste one block at a time; check with `grep -n "EOF" file` |
| Trivy install ends with no error text, or `404` | The pinned version was removed upstream; the install script fails silently | Check the version exists first; use `curl -fL` to see 404s. Use v0.77.0 or newer |
| Trivy reports `setuptools 70.3.0` but `pip list` shows a newer one | A false alarm: pip ships a bill-of-materials file that lists a bundled setuptools | Remove pip and setuptools from the final image (`pip uninstall -y pip setuptools wheel`) |
| `python: command not found` in `scan_local.sh` | The virtual environment was not active | `source .venv/bin/activate` (the script now does this by itself) |
| Gemini returns `404` | The model name was retired for your key | List models, test them, use the lite alias; the script falls back automatically |
| Gemini returns `503` or `429` | Google's servers are busy, or a quota was reached | Wait and retry; the script retries and falls back |
| Pipeline: `no tests ran`, exit code 5 | pytest found no test files, so `tests/test_app.py` was not committed | Create and commit the test file |
| `cat: reports/ai_report.md: No such file` in the last step | An earlier step failed, so the report was never created | Find the **first red step** and fix that |
| Pipeline: `curl: blank argument` with `HOOK:` empty | The `RENDER_DEPLOY_HOOK` secret does not exist in this repo | Add it under Secrets (not Variables), in the right repo |
| `git pull remote ai-devsecops-scanner` fails | `<remote> <branch>` in git's hint are placeholders | The command is `git pull origin main` |
| `git push` rejected: `non-fast-forward` | GitHub has a commit you do not have | `git pull origin main --allow-unrelated-histories --no-rebase`, then push |
| Pipeline: `NameError: name 'fix' is not defined` | A conflict marker was only half-deleted and got committed | Remove markers, run `python -m py_compile`, and `grep` for markers before `git add` |
| apt upgrade stops with a dpkg error about `libcurl3-gnutls` | Two packages claimed the same file after a very large upgrade | `sudo dpkg --remove libcurl3-gnutls:amd64`, then `sudo apt --fix-broken install -y` and `sudo dpkg --configure -a` |
| Google Cloud billing refused my card (`OR_BACR2_31`) | Google's fraud check declined the payment method | Try another card or contact Billing Support; I used Render instead |

General debugging habit: **read the first red step, never the last one**, and copy the exact error text before changing anything.

## What I learned

- **Put security inside the pipeline.** Catching a problem in a pull request is much cheaper than catching it in production.
- **Four scanners find four kinds of problems.** One tool is never enough.
- **A gate must be deterministic.** AI can be wrong or unavailable, so it explains and plain code decides pass or fail.
- **Read the first red step, not the last.** A missing report file was only a side effect. The real cause was a test run that found no tests.
- **Pinned tool versions can disappear.** A removed Trivy version made the install fail silently. Now the install step prints versions, and I check that a version exists before pinning it.
- **Investigate false alarms before silencing them.** I proved the setuptools warning came from a file bundled inside pip, then removed pip from the final image. It made the image smaller too.
- **Least privilege.** Secrets live only in GitHub, the container runs as a normal user, and the image has no package installer.
- **AI services change and get busy.** Model names get retired (404) and servers get overloaded (503). The script retries, falls back to other models, and never lets the AI decide the gate.
- **Free hosting has limits.** Apps sleep when idle, and free hours are shared between services in one workspace.
- **Git skills in practice.** Branches and pull requests, SSH keys instead of passwords, fixing a `non-fast-forward` rejection, and resolving a merge conflict safely.
- **Tooling skills.** WSL with Docker Desktop, Python's externally-managed-environment rule, shell here-document mistakes, `sed` with previews and backups, and reading GitHub Actions logs.

## What you can learn from this project

- How to add security scanning to a CI/CD pipeline with free tools.
- How to turn raw scanner output into explanations people can understand.
- How to block risky changes with a gate and prove it with a pull request.
- How to build, tag and publish a Docker image, and deploy it automatically.
- How to debug a failing pipeline: find the first failing step and read its log.

Feel free to fork it and replace the app with your own.

## Limitations and roadmap

**Limitations**

- Free hosting sleeps when idle, so the first request after a pause is slow.
- Trivy runs with `--ignore-unfixed`, so issues with no available fix do not block a deploy.
- The AI explanation is advice. Always review the raw findings listed in the report.
- The demo key and insecure code are fake and were never merged into `main`.

**Roadmap**

- Keyless cloud authentication (Workload Identity Federation) and a deploy to Google Cloud Run
- Infrastructure-as-code scanning with Checkov or tfsec
- Slack or email alert when the gate blocks a change
- A risk score from 1 to 10 for each push

## Author

Sohail Abbas, DevOps engineer. 
Connect with me on LinkedIn: https://www.linkedin.com/in/sohailabbasdevops/

**Portfolio**: https://github.com/Sohail-DevOps
