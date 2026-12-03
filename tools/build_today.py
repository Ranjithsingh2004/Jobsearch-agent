"""Record today's Bangalore email applications and build the form-apply shortlist."""
import csv
import json
import re

SENT = [
    ("2026-12-03", "Bangalore", "Nasu Group", "Full Stack / MERN Stack Intern",
     "careers@nasugroup.com", "https://hiredoor.in/jobs/full-stack-mern-stack-intern-60e4b9",
     "Application: Full Stack / MERN Stack Intern at Nasu Group", "1a23ad6b02c5385d"),
    ("2026-12-03", "Bangalore", "Saina Cloud Software Solutions", "AI & Python Developer Intern",
     "hr@sainacloud.com", "https://hiredoor.in/jobs/ai-python-developer-intern-059a17",
     "Application: AI & Python Developer Intern at Saina Cloud Software Solutions", "1a23ad77745ef2f8"),
    ("2026-12-03", "Bangalore / Noida", "HCLSoftware", "Full Stack Developer",
     "harshitharama.hegde@hcl-software.com", "https://hiredoor.in/jobs/full-stack-developer-7e4f2e",
     "Application: Full Stack Developer at HCLSoftware (Bangalore)", "1a23ad77787ce9c5"),
    ("2026-12-03", "Bangalore", "People 2 Pay Management Pvt Ltd", "Data Transformation Analyst",
     "shruthi@people2pay.com", "https://hiredoor.in/jobs/data-transformation-analyst-067de6",
     "Application: Data Transformation Analyst at People 2 Pay Management", "1a23ad776448d1e4"),
    ("2026-12-03", "Bangalore / Chennai", "Muthoot Capital Services Ltd", "Data Scientist Intern",
     "santra.j@muthootcap.com", "https://hiredoor.in/jobs/data-scientist-intern-55e18d",
     "Application: Data Scientist Intern at Muthoot Capital Services", "1a23ad77617fa703"),
    ("2026-12-03", "Bangalore", "Capslock Marketplaces", "Junior Backend Engineer",
     "manish@voiceclub.app", "https://hiredoor.in/jobs/junior-backend-engineer-449b89",
     "Application: Junior Backend Engineer at Capslock Marketplaces", "1a23ad7777854988"),
    ("2026-12-03", "Bengaluru", "Provision", "Research Engineer",
     "build@provisionlabs.com", "https://hiredoor.in/jobs/research-engineer-3e9757",
     "Application: Research Engineer at Provision", "1a23ad7777ae3967"),
]

HEADER = ["date", "city", "company", "role", "email", "job_url", "subject", "gmail_message_id", "status"]

with open("applications_log.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(HEADER)
    for row in SENT:
        w.writerow(list(row) + ["Sent - resume attached"])

# ---- form-apply shortlist -------------------------------------------------
rows = []
for path in ("tools/hd_bangalore.json", "tools/hd_bangalore2.json"):
    with open(path, encoding="utf-8") as f:
        rows.extend(json.load(f))

APPLIED = {
    "nasugroup.com", "sainacloud.com", "hcl-software.com", "people2pay.com",
    "muthootcap.com", "voiceclub.app", "provisionlabs.com",
    "deccan.ai", "visnaix.com", "freightmate.ai", "redfernstech.com",
    "fridaymediagroup.com", "mitigata.com",
}
KEY = re.compile(r"ai|ml|machine learning|data|python|full stack|backend|software engineer|sde|developer", re.I)

seen = set()
picks = []
for r in rows:
    if "/jobs/" not in r["url"] or r["url"].rstrip("/").endswith(("bangalore", "hyderabad", "pune", "delhi", "noida", "gurgaon", "mumbai", "chennai", "ahmedabad", "kolkata", "internships", "freshers", "remote", "work-from-home", "0-1-years", "1-3-years", "5-plus", "hybrid")):
        continue
    if not r["company"] or not KEY.search(r["title"]):
        continue
    if not re.search(r"angalore|engaluru", r["location"]):
        continue
    key = (r["company"], r["title"])
    if key in seen:
        continue
    seen.add(key)
    if r["emails"] and any(a in r["emails"][0].lower() for a in APPLIED):
        continue
    picks.append(r)

lines = [
    "# Bangalore openings that apply by form/link (no employer email)",
    "",
    "Scanned from HireDoor's Bangalore hubs on 2026-12-03. These do not accept an",
    "email application, so they need the Apply button (Google Form or ATS).",
    "",
    f"Total: {len(picks)} listings.",
    "",
    "| Company | Role | Location | Apply link |",
    "| --- | --- | --- | --- |",
]
for p in picks:
    lines.append(f"| {p['company']} | {p['title']} | {p['location']} | [Apply]({p['url']}) |")
lines += [
    "",
    "## Emailed today (2026-12-03)",
    "",
    "| Company | Role | Email | Status |",
    "| --- | --- | --- | --- |",
]
for row in SENT:
    lines.append(f"| {row[2]} | {row[3]} | {row[4]} | sent, resume attached |")

with open("bangalore_form_apply_20261203.md", "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")

print(f"logged {len(SENT)} applications; shortlist {len(picks)} form-apply roles")
