"""
VendorPulse - Project Summary PDF (finals edition).

Builds docs/VendorPulse_Project_Summary.pdf from the content below.
Run:  python docs/build_summary_pdf.py
"""

import os

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "VendorPulse_Project_Summary.pdf")
# Set (any value) once the EAS build has produced an APK
APK_URL = os.environ.get("VENDORPULSE_APK_URL", "")
ASSETS = os.path.join(HERE, "assets")

# Arial covers the arrows, ≥ and × that the built-in Helvetica lacks
FONT_DIR = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
pdfmetrics.registerFont(TTFont("Body", os.path.join(FONT_DIR, "arial.ttf")))
pdfmetrics.registerFont(TTFont("Body-Bold", os.path.join(FONT_DIR, "arialbd.ttf")))
pdfmetrics.registerFontFamily("Body", normal="Body", bold="Body-Bold")

TEAL = colors.HexColor("#0F766E")
INK = colors.HexColor("#111827")
MUTED = colors.HexColor("#5B6470")
RULE = colors.HexColor("#E4E4E9")
TINT = colors.HexColor("#F3F6F6")

S = {
    "title": ParagraphStyle("title", fontName="Body-Bold", fontSize=22, leading=26, textColor=INK),
    "sub": ParagraphStyle("sub", fontName="Body", fontSize=10.5, leading=14, textColor=MUTED),
    "h": ParagraphStyle("h", fontName="Body-Bold", fontSize=12.5, leading=16, textColor=TEAL, spaceBefore=10, spaceAfter=4, keepWithNext=1),
    "p": ParagraphStyle("p", fontName="Body", fontSize=9.5, leading=13.2, textColor=INK, alignment=TA_LEFT, spaceAfter=4),
    "b": ParagraphStyle("b", fontName="Body", fontSize=9.5, leading=13, textColor=INK, leftIndent=11, bulletIndent=2, spaceAfter=1.5),
    "cell": ParagraphStyle("cell", fontName="Body", fontSize=8.6, leading=11, textColor=INK),
    "cellh": ParagraphStyle("cellh", fontName="Body-Bold", fontSize=8.6, leading=11, textColor=colors.white),
    "cap": ParagraphStyle("cap", fontName="Body", fontSize=8, leading=10, textColor=MUTED, spaceAfter=6),
    "lead": ParagraphStyle("lead", fontName="Body", fontSize=10.5, leading=14.5, textColor=INK, spaceAfter=4),
}

W = A4[0] - 36 * mm  # content width


def P(t, s="p"):
    return Paragraph(t, S[s])


def bullets(items):
    return [Paragraph(t, S["b"], bulletText="\u2022") for t in items]


def table(rows, widths, header=True):
    data = [[P(c, "cellh" if (header and i == 0) else "cell") for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=widths, repeatRows=1 if header else 0)
    style = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, RULE),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]
    if header:
        style += [("BACKGROUND", (0, 0), (-1, 0), TEAL)]
    t.setStyle(TableStyle(style))
    return t


def figure(name, caption, width=W):
    path = os.path.join(ASSETS, name)
    img = Image(path)
    ratio = img.imageHeight / img.imageWidth
    img.drawWidth, img.drawHeight = width, width * ratio
    return KeepTogether([img, P(caption, "cap")])


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Body", 7.5)
    canvas.setFillColor(MUTED)
    canvas.setStrokeColor(RULE)
    canvas.line(18 * mm, 14 * mm, A4[0] - 18 * mm, 14 * mm)
    canvas.drawString(18 * mm, 10 * mm, "VendorPulse \u00b7 ModelX 2.0 Finals \u00b7 Team Nexio")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.restoreState()


def build():
    story = []

    # ---- Title block
    story += [
        P("VendorPulse", "title"),
        P("Early warning for Colombo street vendors: predict cash-flow collapse 24\u201372 hours ahead and send bridge capital first", "sub"),
        Spacer(1, 3),
        P("Project summary \u00b7 30 November 2026 \u00b7 Sahas Abeygunarathne, Team Nexio (University of Moratuwa) \u00b7 IEEE CIS Student Chapter, IIT", "cap"),
    ]
    status = Table([[P(
        "<b>Status.</b> Live API on Render (Singapore) with a Supabase database \u00b7 "
        + ("Android APK built with EAS and ready to install (link in section 6)" if APK_URL else "Android app running in Expo Go; APK build in progress")
        + " \u00b7 17 automated backend tests passing \u00b7 code at github.com/Sahas-sass/VendorPulse", "cell")]], colWidths=[W])
    status.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), TINT), ("BOX", (0, 0), (-1, -1), 0.6, TEAL),
                                ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                                ("LEFTPADDING", (0, 0), (-1, -1), 8)]))
    story += [Spacer(1, 4), status, Spacer(1, 4)]

    # ---- 1. Problem
    story += [P("1. The problem", "h"),
              P("Informal vendors in Colombo live on a daily cash cycle: today's takings buy tomorrow's stock. A flash flood, a bus "
                "strike or a road closure can empty a market for a day or two, and vendors then borrow from money-lenders at "
                "10\u201320% interest a week. Micro-finance NGOs usually help only after a default, when the predatory loan has already been taken."),
              P("<b>VendorPulse moves the NGO field coordinator from recovery to prevention.</b> It shows which of five market zones "
                "(Pettah, Fort, Maligawatta, Maradana, Kollupitiya) are likely to collapse in the next three trading days, why, and how much "
                "zero-interest bridge capital the vendors there need.")]

    # ---- 2. How it works
    story += [P("2. How it works", "h"),
              P("Four layers turn real weather and news into a decision a coordinator can act on and audit."),
              figure("architecture.png", "Figure 1. System architecture.", width=W * 0.76)]
    story += bullets([
        "<b>Ingest.</b> Rain forecast for the next three days (OpenWeatherMap, with Open-Meteo as a free fallback) and Sri Lankan news "
        "feeds (Ada Derana, Newswire, Daily Mirror), fetched in parallel. A scenario simulator can replace these inputs for demos.",
        "<b>Understand.</b> A rule-based extractor links each headline to a zone and finds the disruption type (flood, strike, closure, "
        "unrest, supply), bus route numbers and a severity. Congestion is estimated from rain and news, since Colombo has no free live traffic feed.",
        "<b>Predict.</b> A neural network scores each zone for each of the next three days, explains each score, and sizes the bridge loan.",
        "<b>Act.</b> A FastAPI service with accounts serves the mobile app and records every authorization in Supabase.",
    ])

    # ---- 3. The model
    story += [P("3. The model", "h"),
              figure("network.png", "Figure 2. Network: one shared encoder, two output heads.", width=W * 0.92)]
    story += bullets([
        "<b>Inputs (10):</b> zone vulnerability, rain (two inputs), congestion index, speed drop, suspended bus routes, news severity, "
        "day of week, weekend flag, and a rain \u00d7 traffic interaction term.",
        "<b>Outputs:</b> probability of collapse (foot traffic down 50% or more) and the median (P50) and bad-case (P90) drop. "
        "Status is CRITICAL at \u2265 75%, HIGH RISK at \u2265 45%.",
        "<b>Training:</b> 3,650 zone-days (2 years \u00d7 5 zones) of calibrated synthetic Colombo data; split by time (last 120 days held out, "
        "90 days for validation); pinball loss + 1.5 \u00d7 cross-entropy; AdamW, 150 epochs, best validation checkpoint.",
        "<b>Serving:</b> weights exported to NumPy and checked against PyTorch (difference about 1e-7), so the server needs no PyTorch.",
        "<b>Explanations:</b> each signal (rain, strikes, closures, news) is reset to a normal day and the model re-run; the drop is that "
        "signal's impact in points.",
        "<b>Bridge capital:</b> daily turnover per vendor \u00d7 P50 drop \u00d7 2 days, for each registered vendor in a HIGH RISK or CRITICAL zone.",
    ])

    # ---- 4. Results
    story += [P("4. Results", "h"),
              P("On the held-out last 120 days (600 zone-days), the network catches every collapse with almost no false alarms; both "
                "baselines miss nearly all of them."),
              table([
                  ["Model", "Accuracy", "Precision", "Recall", "F1", "False-positive rate"],
                  ["<b>VendorPulse network</b>", "99.8%", "97.6%", "100%", "<b>0.988</b>", "0.2%"],
                  ["Naive persistence (tomorrow = today)", "88.0%", "12.2%", "12.2%", "0.122", "6.4%"],
                  ["ARIMA(2,1,1) per zone", "93.2%", "0.0%", "0.0%", "0.000", "0.0%"],
              ], [W * 0.36, W * 0.12, W * 0.12, W * 0.11, W * 0.11, W * 0.18]),
              Spacer(1, 6),
              P("<b>Compounding risk is captured.</b> With 44 mm of rain and no other disruption, Pettah stays at 0.1%; the same rain during a "
                "bus strike raises it to 68.3%. In the flash-flood scenario, Pettah (99.8%), Maradana (97.8%) and Maligawatta (95.1%) are "
                "CRITICAL and Pettah's 142 vendors are recommended Rs 4.12M (Rs 29,000 each)."),
              P("<b>Honest reading.</b> The scores show the model learned the relationships in its training data. Foot-traffic labels are "
                "simulated, so real-world accuracy still has to be shown with real repayment or footfall data.")]

    # ---- 5. The app
    story += [P("5. The mobile app", "h"),
              P("An Expo (React Native) app for Android and iPhone, in a single light theme with a branded splash screen.")]
    story += bullets([
        "<b>Sign in / create account.</b> Session kept in the phone's secure keystore for 30 days.",
        "<b>Threats.</b> OpenStreetMap map with a coloured circle per zone, counts by status, total capital needed, zones by urgency.",
        "<b>Zone detail.</b> Probability, countdown to market opening, 3-day bars, reasons with impact points, news evidence, and Authorize.",
        "<b>Dispatches.</b> Team audit log; each dispatch moves Authorized \u2192 Dispatched \u2192 Completed, or is Cancelled.",
        "<b>Settings.</b> Live data or one of four scenarios, how it works, benchmarks, sign out.",
        "<b>In the field.</b> Mode banner (live, scenario, offline, degraded), offline cache, 10-minute refresh, alerts when a zone turns CRITICAL.",
    ])

    # ---- 6. Deployment and security
    story += [P("6. Deployment and security", "h"),
              table([
                  ["Area", "What is in place"],
                  ["Hosting", "Render web service (free plan, Singapore), auto-deploys on push; health check at /api/health"],
                  ["Database", "Supabase PostgreSQL: users, sessions, dispatches, prediction log; row-level security with no public access"],
                  ["Accounts", "PBKDF2-SHA256 passwords (200,000 iterations); random tokens stored only as hashes; 30-day sessions"],
                  ["API protection", "Sign-in required for dispatches and re-ingest; rate limits; input limits (amount \u2264 Rs 50M)"],
                  ["App build", "EAS cloud build; signing key held by Expo; API address set in the build profile"],
              ], [W * 0.2, W * 0.8])]
    if APK_URL:
        story += [Spacer(1, 4), P(
            f'<b>Install the Android app.</b> On the phone, open <link href="{APK_URL}" color="#0F766E"><u>{APK_URL}</u></link>, '
            "open the downloaded file, allow “Install unknown apps” when asked, then create an account. "
            "It connects to the hosted API, so no computer or shared Wi-Fi is needed.", "p")]

    # ---- 7. Limits and next steps
    story += [P("7. Limitations and next steps", "h")]
    story += bullets([
        "<b>Data:</b> retrain with real Colombo rainfall (2024\u201325) and, with NGO partners, real repayment or footfall labels; add fairer baselines (ARIMAX, gradient boosting).",
        "<b>Controls:</b> roles (coordinator requests, manager approves), invite-only sign-up, password reset.",
        "<b>Reach:</b> Sinhala and Tamil news and interface; push notifications from a scheduled server job.",
        "<b>Hosting:</b> the free server sleeps after 15 idle minutes (first request up to a minute); a keep-alive ping or paid plan avoids this.",
    ])

    doc = SimpleDocTemplate(OUT, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=20 * mm,
                            title="VendorPulse \u2014 Project Summary", author="Team Nexio", subject="ModelX 2.0 Finals")
    doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
    return OUT


if __name__ == "__main__":
    print(build())
