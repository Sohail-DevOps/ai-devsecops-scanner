#!/usr/bin/env bash
set -u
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
