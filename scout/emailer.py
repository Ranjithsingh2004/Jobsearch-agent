"""Morning digest email: HTML with plain-text fallback, sent over SMTP.

Defaults target Gmail app passwords (free), but any SMTP host works via env.
"""
import html
import logging
import smtplib
import ssl
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from zoneinfo import ZoneInfo

from .models import ScoredJob


log = logging.getLogger(__name__)

IST = ZoneInfo("Asia/Kolkata")

NAVY = "#0b1220"
CYAN = "#0e7490"


def _pill(score: int) -> str:
    color = "#16a34a" if score >= 80 else "#d97706" if score >= 65 else "#64748b"
    return (
        f'<span style="background:{color};color:#ffffff;border-radius:999px;'
        f'padding:2px 10px;font-size:12px;font-weight:700;">{score}</span>'
    )


def _chips(skills: list[str]) -> str:
    if not skills:
        return ""
    spans = "".join(
        f'<span style="background:#ecfeff;color:{CYAN};border-radius:6px;'
        f'padding:2px 8px;font-size:11px;margin-right:6px;display:inline-block;'
        f'margin-top:4px;">{html.escape(s)}</span>'
        for s in skills
    )
    return f'<div style="margin-top:6px;">{spans}</div>'


def _card(s: ScoredJob, with_pitch: bool) -> str:
    j = s.job
    meta = " &middot; ".join(
        html.escape(x) for x in [j.company, j.location or "Location n/a", j.source] if x
    )
    salary = (
        f'<div style="font-size:12px;color:#334155;margin-top:2px;">{html.escape(j.salary)}</div>'
        if j.salary
        else ""
    )
    reasons = (
        f'<div style="font-size:13px;color:#475569;margin-top:6px;font-style:italic;">'
        f"{html.escape(s.reasons)}</div>"
        if s.reasons
        else ""
    )
    gaps = (
        f'<div style="font-size:12px;color:#b91c1c;margin-top:4px;">Gaps: '
        f"{html.escape(', '.join(s.gaps))}</div>"
        if s.gaps
        else ""
    )
    pitch = ""
    if with_pitch and s.pitch:
        pitch = (
            f'<div style="border-left:3px solid {CYAN};background:#f8fafc;'
            f'padding:8px 12px;margin-top:8px;font-size:13px;color:#0f172a;">'
            f"<b>Paste-ready pitch:</b> {html.escape(s.pitch)}</div>"
        )
    return (
        f'<div style="border:1px solid #e2e8f0;border-radius:10px;padding:14px 16px;'
        f'margin-bottom:12px;">'
        f'<div>{_pill(s.score)} &nbsp;'
        f'<a href="{html.escape(j.url)}" style="color:{NAVY};font-size:15px;'
        f'font-weight:700;text-decoration:none;">{html.escape(j.title)}</a></div>'
        f'<div style="font-size:12px;color:#64748b;margin-top:4px;">{meta}</div>'
        f"{salary}{reasons}{_chips(s.matched_skills)}{gaps}{pitch}"
        f"</div>"
    )


def render_html(
    top: list[ScoredJob],
    maybe: list[ScoredJob],
    stats: dict[str, int],
    scanned_new: int,
) -> str:
    today = datetime.now(IST).strftime("%A, %d %B %Y")
    top_html = "".join(_card(s, with_pitch=True) for s in top) or (
        '<p style="color:#64748b;">No strong matches today. The scout keeps watch.</p>'
    )
    maybe_html = "".join(_card(s, with_pitch=False) for s in maybe)
    maybe_block = (
        f'<h3 style="color:{NAVY};font-size:15px;margin:22px 0 10px;">Worth a look</h3>{maybe_html}'
        if maybe
        else ""
    )
    src_line = " &middot; ".join(
        f"{k}: {'fail' if v < 0 else v}" for k, v in sorted(stats.items())
    )
    return f"""<!DOCTYPE html>
<html><body style="margin:0;padding:0;background:#f1f5f9;font-family:-apple-system,Segoe UI,Roboto,Helvetica,Arial,sans-serif;">
<div style="max-width:620px;margin:0 auto;padding:20px 12px;">
  <div style="background:{NAVY};border-radius:12px 12px 0 0;padding:20px 22px;">
    <div style="color:#ffffff;font-size:19px;font-weight:800;">Job Scout</div>
    <div style="color:#94a3b8;font-size:13px;margin-top:4px;">{today}</div>
    <div style="color:#22d3ee;font-size:13px;margin-top:8px;">
      {len(top)} strong match(es) &middot; {len(maybe)} worth a look &middot; {scanned_new} new postings scanned
    </div>
  </div>
  <div style="background:#ffffff;border-radius:0 0 12px 12px;padding:20px 22px;">
    <h3 style="color:{NAVY};font-size:15px;margin:0 0 10px;">Top matches</h3>
    {top_html}
    {maybe_block}
    <div style="border-top:1px solid #e2e8f0;margin-top:20px;padding-top:10px;
                font-size:11px;color:#94a3b8;">Sources &middot; {src_line}</div>
  </div>
</div>
</body></html>"""


def render_text(top: list[ScoredJob], maybe: list[ScoredJob], scanned_new: int) -> str:
    lines = [f"Job Scout digest - {datetime.now(IST).strftime('%d %b %Y')}",
             f"{len(top)} strong matches, {len(maybe)} worth a look, {scanned_new} new postings scanned", ""]
    for s in top:
        lines.append(f"[{s.score}] {s.job.title} @ {s.job.company} ({s.job.location})")
        lines.append(f"      {s.job.url}")
        if s.reasons:
            lines.append(f"      {s.reasons}")
        if s.pitch:
            lines.append(f"      Pitch: {s.pitch}")
        lines.append("")
    if maybe:
        lines.append("Worth a look:")
        for s in maybe:
            lines.append(f"[{s.score}] {s.job.title} @ {s.job.company} - {s.job.url}")
    return "\n".join(lines)


def send_email(settings: object, subject: str, html_body: str, text_body: str) -> None:
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.email_from or settings.smtp_user
    msg["To"] = settings.email_to
    msg.attach(MIMEText(text_body, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    context = ssl.create_default_context()
    if settings.smtp_port == 465:
        with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, context=context) as server:
            server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
    else:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            server.starttls(context=context)
            server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
    log.info("Digest emailed to %s", settings.email_to)
