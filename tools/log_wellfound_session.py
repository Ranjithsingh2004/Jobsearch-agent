import csv

LISTED = [
 ("CROSSK - Creator of Whitebrinjal","Founding Frontend Developer Intern (React.js & TypeScript)","5137755"),
 ("Fikr","Freelance Web Developer","5206140"),
 ("Appicenter","AWS Certified Developer / AI-ML Engineer","5206317"),
 ("Dieture","AI Developer","4817725"),
 ("Cadel.ai","AI Software Engineer","4872321"),
 ("Impact Analytics","Python Developer","1053169"),
 ("Nosh Robotics","GenAI Intern","4969998"),
 ("SoraSignals","Full Stack Developer Intern","5147771"),
 ("FlexRad","Full Stack Developer - Urgent Hiring","5137344"),
 ("Incubyte","Software Craftsperson Internship","5137162"),
 ("A3 Tech India","AI Implementation Intern (Remote, India / IST)","5137182"),
 ("Parsewave","Remote Python Developer","4562482"),
 ("Circuit House Technologies","Frontend Engineer","4473355"),
 ("Cube","Full Stack AI Engineer","4157977"),
 ("Projection Labs","Founding AI Engineer - RL Environments & Evals","5143305"),
 ("LearnTube.ai","AI Backend Engineer","4493158"),
 ("Steinn Labs","React Frontend Developer","5149747"),
 ("Bidovate","Founding Engineer, Member of Technical Staff","5158610"),
 ("Steinn Labs","Python Backend Developer","5149745"),
 ("Saral Recruitments","Full Stack Developer","4697811"),
 ("Thrivia","Founding Software Engineering Internship","4176556"),
 ("Bhumio","Associate Back End Developer (NodeJS, NestJS)","2757453"),
 ("FlexRad","Full Stack Developer Intern (Urgent)","5153790"),
 ("WebSoulLabs","Full-Stack Web Developer Intern","5206155"),
 ("drytis.com","AI Computer Science Engineer","5105654"),
 ("tutordock.ai","Software Engineering, AI Research","4196770"),
 ("Binocs.co","Forward Deployment Engineer","4697879"),
 ("OneAssure","SDE - Intern","2761004"),
 ("MANTRA4CHANGE SERVICES","Full-Stack Product Engineering Intern - AI-Enabled","4361916"),
 ("Artha Labs (part of Attention Tag)","Machine Learning Engineer","4844645"),
 ("Decentro","Software Development Engineer (SDE)","936512"),
]

CURATED = [
 ("5094794","ML Engineer"),("4879023","Software Engineer / AI Engineer"),("4981464","Software Engineer"),
 ("4791885","Full-Stack Software Engineer"),("5206370","Full Stack Software Engineer"),
 ("3280557","Software Engineer (Backend - Python + Django)"),("5127245","Generative AI Engineer"),
 ("4897619","Full-Stack Developer - AI SaaS"),("4970040","AI Backend Developer"),
 ("4153297","Full Stack Software Engineer (React / Python / AWS)"),("5135384","AI Engineer - B2B SaaS (Remote)"),
 ("4809496","Software Engineer (Django)"),("4751204","Python + Docker Software Engineer"),
 ("4849742","Software Engineer - AI-Assisted Development"),("4742380","Founding Software Engineer"),
 ("4302012","AI Engineer"),("3528383","Full Stack Application Developer"),
 ("4949402","Software Engineering Intern"),("3547996","Full-Stack Developer Intern (AI + Backend)"),
 ("5133360","Node.js Developer (Backend)"),
]

p = "applications_log.csv"
rows = list(csv.DictReader(open(p, encoding="utf-8")))
fields = list(rows[0].keys())
have = {r["gmail_message_id"] for r in rows}
added = 0

for comp, role, jid in LISTED:
    key = "wellfound:" + jid
    if key in have: continue
    rows.append({"date":"2026-12-06","city":"Bengaluru / Remote-India","company":comp,"role":role,
                 "email":"portal:wellfound","job_url":"https://wellfound.com/jobs/"+jid,
                 "subject":"Wellfound application - profile + tailored note",
                 "gmail_message_id":key,"status":"Applied on Wellfound - Pending"})
    added += 1

for jid, role in CURATED:
    key = "wellfound:" + jid
    if key in have: continue
    rows.append({"date":"2026-12-06","city":"India (remote/hybrid)","company":"(company on job page)","role":role,
                 "email":"portal:wellfound","job_url":"https://wellfound.com/jobs/"+jid,
                 "subject":"Wellfound application - profile + tailored note",
                 "gmail_message_id":key,"status":"Applied on Wellfound - submitted via site apply"})
    added += 1

w = csv.DictWriter(open(p,"w",newline="",encoding="utf-8"), fieldnames=fields, lineterminator="\r\n")
w.writeheader(); w.writerows(rows)
print("added", added, "total rows", len(rows))
from collections import Counter
print(Counter(r["status"].split(" - ")[0] for r in rows))
print("wellfound today:", sum(1 for r in rows if r["date"]=="2026-12-06" and r["email"]=="portal:wellfound"))
print("email today:", sum(1 for r in rows if r["date"]=="2026-12-06" and r["email"]!="portal:wellfound"))
