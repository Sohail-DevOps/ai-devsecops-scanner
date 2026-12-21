# AI DevSecOps Scanner

[![Pipeline](https://github.com/Sohail-DevOps/ai-devsecops-scanner/actions/workflows/devsecops.yml/badge.svg)](https://github.com/Sohail-DevOps/ai-devsecops-scanner/actions/workflows/devsecops.yml)
![Docker pulls](https://img.shields.io/docker/pulls/DOCKERHUB_USER_HERE/ai-devsecops-scanner)

A CI/CD pipeline that **checks every code change for security problems, explains them in simple words with AI, and blocks unsafe code from going live.**

**Live demo:** RENDER_URL_HERE
(Free hosting: the first visit can take about a minute while the app wakes up.)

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

## See it work: the red-then-green demo

1. I opened a pull request containing a **fake** secret, unsafe shell code, weak hashing and an old library.
2. The pipeline went **red** and the gate blocked the change.
3. Gemini explained each problem on the pull request.
4. I removed the problems and pushed again. The pipeline went **green**.

Screenshots: add `docs/red-run.png`, `docs/ai-comment.png` and `docs/green-run.png` here.

> The key and the insecure code in this demo are fake and were never merged into `main`.

## Run it yourself

With Docker (the image is published by the pipeline):

```bash
# Download and run the published image, then open http://localhost:8000
docker run --rm -p 8000:8000 DOCKERHUB_USER_HERE/ai-devsecops-scanner:latest
```

From source on Linux, Mac or Windows with WSL:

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

# Run all the scanners locally (needs Docker, Gitleaks and Trivy installed)
export GEMINI_API_KEY="your-key"
bash scripts/scan_local.sh
```

## Project structure

```text
app/                 Flask web app: page, health check, templates, example reports
tests/               Automatic tests
scripts/             ai_explain.py reads scanner results, asks Gemini, writes the report
                     scan_local.sh runs the whole scan on a laptop
Dockerfile           Small image that runs as a normal user, without pip
.github/workflows/   The pipeline (devsecops.yml)
.gitleaks.toml       Secret scanner settings
```

## Pipeline secrets

Set these in GitHub under Settings, Secrets and variables, Actions.

| Name | Purpose |
|---|---|
| `GEMINI_API_KEY` | AI explanations |
| `DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN` | Publish the image to Docker Hub |
| `RENDER_DEPLOY_HOOK` | Trigger the deploy on Render |

No secret is stored in the code. The pipeline reads them from GitHub only.

## What I learned

- **Put security inside the pipeline.** Catching a problem in a pull request is much cheaper than catching it in production.
- **Four scanners find four kinds of problems.** One tool is never enough.
- **A gate must be deterministic.** AI can be wrong or unavailable, so it explains and plain code decides pass or fail.
- **Read the first red step, not the last.** A missing report file was only a side effect. The real cause was that `pytest` found no tests and exits with code 5.
- **Pinned tool versions can disappear.** Trivy v0.58.1 was removed upstream and the install failed silently. Now the install step prints versions, and I check that a version exists before pinning it.
- **Investigate false alarms before silencing them.** Trivy flagged setuptools 70.3.0. I proved it came from a bill-of-materials file bundled inside pip, while the real setuptools was newer. Removing pip from the final image fixed it and made the image smaller.
- **Least privilege.** Secrets live only in GitHub, the container runs as a normal user, and the image has no package installer.
- **Deploy what you tested.** Images are tagged with the commit ID, so every deploy is traceable and can be rolled back.
- **AI services change and get busy.** Model names get retired (404) and servers get overloaded (503). The script retries, falls back to other models, and never lets the AI decide the gate.
- **Free hosting has limits.** Apps sleep when idle, and free hours are shared between services in one workspace.
- **Git skills in practice.** Branches and pull requests, SSH keys instead of passwords, fixing a `non-fast-forward` rejection, and resolving a merge conflict (then checking for leftover markers).
- **Tooling skills.** WSL with Docker Desktop, Python's externally-managed-environment rule, shell here-document mistakes, and reading GitHub Actions logs.

## What you can learn from this project

- How to add security scanning to a CI/CD pipeline with free tools.
- How to turn raw scanner output into explanations people can understand.
- How to block risky changes with a gate and prove it with a pull request.
- How to build, tag and publish a Docker image, and deploy it automatically.
- How to debug a failing pipeline: find the first failing step and read its log.

Feel free to fork it and replace the app with your own.

## Limitations

- Free hosting sleeps when idle, so the first request after a pause is slow.
- Trivy runs with `--ignore-unfixed`, so issues with no available fix do not block a deploy.
- The AI explanation is advice. Always review the raw findings listed in the report.

## Roadmap

- Keyless cloud authentication (Workload Identity Federation) and a deploy to Google Cloud Run
- Infrastructure-as-code scanning with Checkov or tfsec
- Slack or email alert when the gate blocks a change
- A risk score from 1 to 10 for each push

## Author

Sohail Abbas, DevOps engineer. Connect with me on LinkedIn: ADD_YOUR_LINKEDIN_LINK_HERE
