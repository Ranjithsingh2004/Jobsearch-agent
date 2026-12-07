"""Replace the "(company on job page)" placeholders in applications_log.csv with the
real startup names read from wellfound.com/jobs/applications (keyed by job id)."""
import csv
import sys

PATH = "applications_log.csv"

# job id -> startup name, scraped from the signed-in Wellfound applications page
COMPANIES = {
    "5094794": "PrivaSapien",
    "4879023": "JuiceLabs AI",
    "4981464": "Vested Finance",
    "4791885": "Catalysts",
    "5206370": "Ajaya Labs",
    "3280557": "Return Rabbit (By ShipStation Global)",
    "5127245": "autonent",
    "4897619": "Tecavy",
    "4970040": "RapidData",
    "4153297": "Agile Receivables",
    "5135384": "Wisetr Technology",
    "4809496": "QuickSync",
    "4751204": "Vraify",
    "4849742": "Secular Labs",
    "4742380": "Neugence Technology",
    "4302012": "drytis",
    "3528383": "RapidData",
    "4949402": "quavyn",
    "3547996": "Aneero",
    "5133360": "BugRadar",
}

PLACEHOLDER = "(company on job page)"

with open(PATH, newline="", encoding="utf-8") as fh:
    rows = list(csv.DictReader(fh))
    fields = list(rows[0].keys())

fixed = 0
unresolved = []
for row in rows:
    if row["company"] != PLACEHOLDER:
        continue
    job_id = row["gmail_message_id"].split(":", 1)[-1].strip()
    name = COMPANIES.get(job_id)
    if not name:
        unresolved.append(job_id)
        continue
    row["company"] = name
    fixed += 1

with open(PATH, "w", newline="", encoding="utf-8") as fh:
    writer = csv.DictWriter(fh, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

print(f"fixed={fixed} unresolved={unresolved} rows={len(rows)}")
if unresolved:
    sys.exit(1)
