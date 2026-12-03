
from flask import Flask, render_template, request, jsonify
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path
import smtplib
import os

app = Flask(__name__)

EMAIL_TO = "keremmcayla@icloud.com"
BASE_DIR = Path(__file__).resolve().parent
ENV_FILE = BASE_DIR / ".env"


def load_settings():
    if ENV_FILE.is_file():
        for line in ENV_FILE.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()

            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            key = key.strip()
            value = value.strip().strip('"').strip("'")

            if key and value:
                os.environ[key] = value

    email_user = os.environ.get("ICLOUD_USER", "").strip()
    email_password = os.environ.get("ICLOUD_APP_PASSWORD", "").strip()

    return email_user, email_password


# Ayarları sadece başlangıçta yükle
EMAIL_USER, EMAIL_PASSWORD = load_settings()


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

    if not EMAIL_USER or not EMAIL_PASSWORD:
        app.logger.error(
            "Missing settings: user=%s password=%s",
            bool(EMAIL_USER),
            bool(EMAIL_PASSWORD)
        )
        return jsonify({
            "success": False,
            "error": "Email settings missing"
        }), 500

    device = data.get("device", "Unknown")
    if device not in ("PC", "Mobile"):
        device = "Unknown"

    ip = request.remote_addr or "Unknown"

    msg = EmailMessage()
    msg["Subject"] = "TT6S - New Verification"
    msg["From"] = f"TT6S <{EMAIL_USER}>"
    msg["To"] = EMAIL_TO

    msg.set_content(
        "TT6S NEW VERIFICATION\n\n"
        f"Device: {device}\n"
        f"IP Address: {ip}\n"
        f"Date: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n"
    )

    try:
        with smtplib.SMTP(
            "smtp.mail.me.com",
            587,
            timeout=20
        ) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.ehlo()
            smtp.login(EMAIL_USER, EMAIL_PASSWORD)
            smtp.send_message(msg)

        app.logger.info("TT6S email sent successfully.")
        return jsonify({"success": True})

    except Exception:
        app.logger.exception("TT6S email sending failed.")
        return jsonify({
            "success": False,
            "error": "Email sending failed"
        }), 500


if __name__ == "__main__":
    print("========== TT6S ==========", flush=True)
    print("EMAIL USER:", bool(EMAIL_USER), flush=True)
    print("EMAIL PASSWORD:", bool(EMAIL_PASSWORD), flush=True)

    app.run(
        host="127.0.0.1",
        port=5000,
        debug=False
    )
