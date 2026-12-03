
from flask import Flask, render_template, request, jsonify
from datetime import datetime, timezone
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from pathlib import Path
import json
import os

app = Flask(__name__)

BASE_DIR = Path(__file__).resolve().parent

RESEND_API_KEY = os.environ.get("RESEND_API_KEY", "").strip()
EMAIL_FROM = os.environ.get(
    "EMAIL_FROM",
    "TT6S <onboarding@resend.dev>"
).strip()
EMAIL_TO = os.environ.get("EMAIL_TO", "").strip()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/verify", methods=["POST"])
def verify():
    data = request.get_json(silent=True) or {}

    if data.get("consent") is not True:
        return jsonify({
            "success": False,
            "error": "Consent required"
        }), 400

    if not RESEND_API_KEY or not EMAIL_TO:
        app.logger.error("Resend environment variables are missing.")
        return jsonify({
            "success": False,
            "error": "Email settings missing"
        }), 500

    device = data.get("device", "Unknown")

    if device not in ("PC", "Mobile"):
        device = "Unknown"

    current_time = datetime.now(timezone.utc).strftime(
        "%d/%m/%Y %H:%M:%S UTC"
    )

    email_data = {
        "from": EMAIL_FROM,
        "to": [EMAIL_TO],
        "subject": "TT6S - New Verification",
        "text": (
            "TT6S NEW VERIFICATION\n\n"
            f"Device: {device}\n"
            f"Date: {current_time}\n"
        )
    }

    payload = json.dumps(email_data).encode("utf-8")

    req = Request(
        "https://api.resend.com/emails",
        data=payload,
        headers={
            "Authorization": f"Bearer {RESEND_API_KEY}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urlopen(req, timeout=20) as response:
            result = json.loads(response.read().decode("utf-8"))

        app.logger.info("Resend email sent successfully.")

        return jsonify({
            "success": True,
            "message": "Email sent"
        })

    except HTTPError as error:
        error_text = error.read().decode(
            "utf-8",
            errors="replace"
        )

        app.logger.error(
            "Resend API error: %s - %s",
            error.code,
            error_text
        )

        return jsonify({
            "success": False,
            "error": "Email sending failed"
        }), 502

    except (URLError, TimeoutError, OSError):
        app.logger.exception("Resend connection failed.")

        return jsonify({
            "success": False,
            "error": "Email service unavailable"
        }), 502


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000)),
        debug=False
    )
