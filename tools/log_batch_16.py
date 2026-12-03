import csv

NEW = [
    ("Vahan", "Software / AI Engineer (general application)", "hr@vahan.ai",
     "https://vahan.ai/careers", "Application: Software / AI Engineer at Vahan (Bengaluru)", "1a23b1aaeb93ea1a"),
    ("Portea Medical", "Software / AI Engineer (general application)", "hr@portea.com",
     "https://portea.com/careers", "Application: Software / AI Engineer at Portea Medical (Bengaluru)", "1a23b1aae0c38a51"),
    ("Tiger Analytics", "Software / AI Engineer (general application)", "careers@tigeranalytics.com",
     "https://tigeranalytics.com/careers", "Application: Software / AI Engineer at Tiger Analytics (Bengaluru)", "1a23b1aae7becf25"),
    ("Tarento Technologies", "Software / AI Engineer (general application)", "careers@tarento.com",
     "https://tarento.com/contact", "Application: Software / AI Engineer at Tarento Technologies (Bengaluru)", "1a23b1ab088c54f5"),
    ("Incture", "Software / AI Engineer (general application)", "careers@incture.com",
     "https://incture.com/careers", "Application: Software / AI Engineer at Incture (Bengaluru)", "1a23b1aafda5fefd"),
    ("Kanerika", "Software / AI Engineer (general application)", "hr@kanerika.com",
     "https://kanerika.com/contact-us", "Application: Software / AI Engineer at Kanerika (Bengaluru)", "1a23b1aae8178bdd"),
    ("smallcase", "Software / AI Engineer (general application)", "work@smallcase.com",
     "https://smallcase.com/about", "Application: Software / AI Engineer at smallcase (Bengaluru)", "1a23b1ab0de9b191"),
    ("Instamojo", "Software / AI Engineer (general application)", "jobs@instamojo.com",
     "https://instamojo.com/contact", "Application: Software / AI Engineer at Instamojo (Bengaluru)", "1a23b1aae3214fe3"),
    ("Money View", "Software / AI Engineer (general application)", "career@moneyview.in",
     "https://moneyview.in/careers", "Application: Software / AI Engineer at Money View (Bengaluru)", "1a23b1b7688723f6"),
    ("BrowserStack", "Software / AI Engineer (general application)", "careers@browserstack.com",
     "https://browserstack.com/careers", "Application: Software / AI Engineer at BrowserStack (Bengaluru)", "1a23b1b7430aafba"),
    ("Publicis Sapient", "Software / AI Engineer (general application)", "hiring@publicissapient.com",
     "https://publicissapient.com/careers", "Application: Software / AI Engineer at Publicis Sapient (Bengaluru)", "1a23b1b7530831bf"),
    ("Zensar", "Software / AI Engineer (general application)", "careers@zensar.com",
     "https://zensar.com/contact-us", "Application: Software / AI Engineer at Zensar (Bengaluru)", "1a23b1b756d7a814"),
    ("Robosoft Technologies", "Software / AI Engineer (general application)", "careers@robosoftin.com",
     "https://robosoftin.com/careers", "Application: Software / AI Engineer at Robosoft Technologies (Bengaluru)", "1a23b1b745b9ec01"),
    ("BitSilica Technologies", "Software / AI Engineer (general application)", "careers@bitsilica.com",
     "https://bitsilica.com/contact", "Application: Software / AI Engineer at BitSilica Technologies (Bengaluru)", "1a23b1b75fe25f51"),
    ("Ceremorphic", "Software / AI Engineer (general application)", "careers@ceremorphic.com",
     "https://ceremorphic.com/careers", "Application: Software / AI Engineer at Ceremorphic (Bengaluru)", "1a23b1b77b8fdd42"),
    ("PHFI", "Data Programmer (resend naming the vacancy)", "recruit@phfi.org",
     "https://jobfound.org/job/indian-institutes-of-public-health-iiphs-is-hiring-for-data-programmer-greater-bengaluru-area-india-19-november-2026",
     "Application: Data Programmer (Greater Bengaluru) at PHFI - Ranjith Singh", "1a23b1b75c3a5bf1"),
]

path = "applications_log.csv"
rows = list(csv.DictReader(open(path, encoding="utf-8")))
fields = list(rows[0].keys())

for r in rows:
    if r["gmail_message_id"] == "1a23aebeaa4b462f":
        r["status"] = "Sent - auto-acknowledgement (resend sent naming the vacancy)"

for company, role, email, url, subject, mid in NEW:
    rows.append({
        "date": "2026-12-03", "city": "Bengaluru", "company": company, "role": role,
        "email": email, "job_url": url, "subject": subject,
        "gmail_message_id": mid, "status": "Sent - resume attached",
    })

with open(path, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=fields, lineterminator="\r\n")
    w.writeheader()
    w.writerows(rows)

print("rows now:", len(rows))
print("distinct emails:", len({r["email"] for r in rows}))
