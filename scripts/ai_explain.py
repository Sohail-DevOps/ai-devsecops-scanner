"""Read scanner reports, ask Gemini to explain them, write reports/ai_report.md."""
import json
import os
fix/gemini-model
import time
from datetime import datetime, timezone
main
from pathlib import Path

import requests

REPORTS = Path("reports")
MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-lite-latest")
API_KEY = os.environ.get("GEMINI_API_KEY")


def load(name):
    path = REPORTS / name
    if not path.exists() or path.stat().st_size == 0:
        return None
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def collect():
    findings = []

    for item in load("gitleaks.json") or []:
        findings.append({
            "tool": "Gitleaks",
            "severity": "HIGH",
            "title": item.get("Description", "Secret found"),
            "where": f'{item.get("File")}:{item.get("StartLine")}',
            "detail": "A secret value was found in the code.",
        })

    bandit = load("bandit.json") or {}
    for item in bandit.get("results", []):
        findings.append({
            "tool": "Bandit",
            "severity": item["issue_severity"],
            "title": f'{item["test_id"]} {item["test_name"]}',
            "where": f'{item["filename"]}:{item["line_number"]}',
            "detail": item["issue_text"],
        })

    audit = load("pip-audit.json") or {}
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

    trivy = load("trivy.json") or {}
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
    return any(f["severity"].upper() in ("HIGH", "CRITICAL") for f in findings)


# Models to try, in order (duplicates removed, order kept)
MODELS = list(dict.fromkeys([MODEL, "gemini-flash-lite-latest", "gemini-flash-latest", "gemini-3.5-flash"]))
RETRY_CODES = (429, 500, 502, 503, 504)     # "busy" or "try again" answers from Google


def ask_gemini(findings):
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
    for model in MODELS:                                   # go through the models one by one
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        for attempt in range(3):                           # up to 3 tries per model
            response = requests.post(
                url,
                headers={"x-goog-api-key": API_KEY, "Content-Type": "application/json"},
                json={"contents": [{"parts": [{"text": prompt}]}]},
                timeout=60,
            )
            if response.status_code == 200:                # success: join all text parts of the answer
                parts = response.json()["candidates"][0]["content"]["parts"]
                return "".join(part.get("text", "") for part in parts)
            last_error = f"{model}: HTTP {response.status_code}"
            if response.status_code in RETRY_CODES:        # Google is busy: wait, then try again
                time.sleep(3 * (attempt + 1))              # waits 3, 6, 9 seconds
                continue
            break                                          # 404 or similar: give up on this model, try the next
    raise RuntimeError(last_error)                         # every model failed


def main():
    REPORTS.mkdir(exist_ok=True)
    findings = collect()
    failed = should_fail(findings)

    counts = {}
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
            except Exception as err:
                explanation = f"AI explanation failed ({err}). Raw findings are listed below."
        lines += ["", "## AI explanation", "", explanation, "", "## Raw findings", ""]
        lines += [f"- [{f['severity']}] {f['tool']}: {f['title']} ({f['where']})" for f in findings]
    else:
        lines += ["", "No problems found. Safe to deploy."]

    (REPORTS / "ai_report.md").write_text("\n".join(lines), encoding="utf-8")
    (REPORTS / "gate.txt").write_text("FAIL" if failed else "PASS", encoding="utf-8")
    summary = {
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
