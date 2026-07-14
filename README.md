# Job Scout on Vercel

Daily AI job digest, fully serverless. All configuration (API keys, email,
search terms, resume) happens in the web UI; the only dashboard step is
connecting a Blob store.

## Setup after deploy (one time, ~3 minutes)
1. Vercel dashboard -> your project -> Storage -> Create Database -> Blob.
   Choose **Private** access. Connect it to this project.
2. Redeploy (Deployments -> ... -> Redeploy) so BLOB_READ_WRITE_TOKEN loads.
3. Open the site, create your admin password, paste your keys, hit
   "Run now" to test. Done: the cron fires daily between 6:30-7:30 AM IST
   (Hobby-plan crons trigger within the scheduled hour, per Vercel docs).

Optional hardening: add a CRON_SECRET env var (random 16+ chars) in project
settings. Vercel sends it automatically on cron calls and the endpoint then
rejects everything else. Without it, a 6-hour minimum-interval guard limits
abuse of the public cron path.

## Free keys
- OpenRouter: openrouter.ai/keys
- NVIDIA NIM: build.nvidia.com (failover when OpenRouter rate-limits)
- Adzuna: developer.adzuna.com (recommended: best India coverage)
- Jooble: jooble.org/api/about
- Gmail app password: myaccount.google.com/apppasswords (needs 2FA)

## Local dev
pip install -r requirements.txt uvicorn
uvicorn main:app --reload   # state falls back to in-memory without a Blob token
