import csv

NEW = [
    ("Tiger Analytics", "BFS (Analyst, Senior Analyst, Associate, Senior Associate)", "careers@tigeranalytics.com",
     "https://careers.tigeranalytics.com/tigeranalytics/jobview/bfs-analyst-senior-analyst-associate-senior-associate--chennai-bangalore-hyderabad-2026081216010319?id=1159224",
     "Application: BFS Analyst (Bengaluru) at Tiger Analytics - Ranjith Singh", "1a23b20e3f4c439a"),
    ("Money View", "QA Engineer-1", "career@moneyview.in",
     "https://moneyview.darwinbox.in/ms/candidatev2/main/careers/jobDetails/a6b1127e0481e1",
     "Application: QA Engineer-1 (Bengaluru) at Money View - Ranjith Singh", "1a23b213aba89a64"),
]

path = "applications_log.csv"
rows = list(csv.DictReader(open(path, encoding="utf-8")))
fields = list(rows[0].keys())

for company, role, email, url, subject, mid in NEW:
    rows.append({
        "date": "2026-12-03", "city": "Bengaluru", "company": company, "role": role,
        "email": email, "job_url": url, "subject": subject,
        "gmail_message_id": mid, "status": "Sent - specific role applied by email (portal form not submitted)",
    })

with open(path, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
    w.writeheader()
    w.writerows(rows)

print("rows now:", len(rows))
