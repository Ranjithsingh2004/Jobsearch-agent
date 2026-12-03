"""Filter a career-mail scan down to addresses we have not seen or emailed yet."""
import csv
import json
import sys


def load_known(scan_files, log_file):
    emails, domains = set(), set()
    for f in scan_files:
        try:
            for r in json.load(open(f)):
                domains.add(r["domain"])
                emails.update(e.lower() for e in r["emails"])
        except FileNotFoundError:
            pass
    try:
        for row in csv.DictReader(open(log_file, encoding="utf-8")):
            emails.add(row["email"].lower())
            domains.add(row["email"].split("@")[-1].lower())
    except FileNotFoundError:
        pass
    return emails, domains


def main():
    scan_file = sys.argv[1]
    known_emails, known_domains = load_known(
        ["tools/career_mails.json", "tools/career_mails2.json"], "applications_log.csv"
    )
    new = []
    for r in json.load(open(scan_file)):
        fresh = sorted({e.lower() for e in r["emails"]} - known_emails)
        if fresh:
            new.append({"domain": r["domain"], "emails": fresh,
                        "sources": {e: r["sources"].get(e, "") for e in fresh}})
    print(json.dumps(new, indent=1))
    print(f"\nunused addresses: {len(new)} on {len(set(x['domain'] for x in new))} domains",
          file=sys.stderr)


if __name__ == "__main__":
    main()
