import os
import json
import hmac
import time
import hashlib
import sqlite3
import requests

from urllib.parse import parse_qsl
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")

DATABASE = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "users.db"
)


def get_user(token):
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    try:
        user = connection.execute(
            """
            SELECT user_id, first_name, last_name,
                   username, language_code
            FROM users
            WHERE token = ?
            """,
            (token,)
        ).fetchone()

        return user

    finally:
        connection.close()


def verify_telegram(init_data):
    if not BOT_TOKEN or not init_data:
        return None

    try:
        data = dict(parse_qsl(init_data, keep_blank_values=True))

        received_hash = data.pop("hash", None)

        if not received_hash:
            return None

        data_check_string = "\n".join(
            f"{key}={value}"
            for key, value in sorted(data.items())
        )

        secret_key = hmac.new(
            b"WebAppData",
            BOT_TOKEN.encode(),
            hashlib.sha256
        ).digest()

        calculated_hash = hmac.new(
            secret_key,
            data_check_string.encode(),
            hashlib.sha256
        ).hexdigest()

        if not hmac.compare_digest(calculated_hash, received_hash):
            return None

        auth_date = int(data.get("auth_date", 0))

        # Reject data older than 24 hours or from the future
        current_time = int(time.time())

        if current_time - auth_date > 86400:
            return None

        if auth_date > current_time + 60:
            return None

        telegram_user = json.loads(data.get("user", "{}"))

        user_id = telegram_user.get("id")

        if not isinstance(user_id, int):
            return None

        return user_id

    except (ValueError, TypeError, KeyError):
        return None


def check_personal_link(token, init_data):
    if not token:
        return None, "Personal link is missing"

    telegram_id = verify_telegram(init_data)

    if telegram_id is None:
        return None, "Telegram authentication failed"

    try:
        user = get_user(token)
    except sqlite3.Error:
        return None, "Database error"

    if user is None:
        return None, "Invalid personal link"

    if telegram_id != user["user_id"]:
        return None, "This link belongs to another Telegram account"

    return user, None


@app.route("/")
def home():
    return send_from_directory(".", "camera.html")


@app.route("/verify-telegram", methods=["POST"])
def verify_telegram_route():
    data = request.get_json(silent=True) or {}

    token = data.get("token")
    init_data = data.get("init_data")

    user, error = check_personal_link(token, init_data)

    if error:
        return jsonify({
            "ok": False,
            "error": error
        }), 403

    return jsonify({
        "ok": True,
        "message": "Telegram account verified"
    })


@app.route("/send-photo", methods=["POST"])
def send_photo():

    if not BOT_TOKEN or not CHAT_ID:
        return jsonify({
            "ok": False,
            "error": "Server configuration missing"
        }), 500

    token = request.form.get("token")
    init_data = request.form.get("init_data")

    # Verify Telegram identity again before sending
    user, error = check_personal_link(token, init_data)

    if error:
        return jsonify({
            "ok": False,
            "error": error
        }), 403

    photo = request.files.get("photo")

    if photo is None:
        return jsonify({
            "ok": False,
            "error": "No photo received"
        }), 400

    first_name = user["first_name"] or "Not provided"
    last_name = user["last_name"] or "Not provided"
    username = (
        "@" + user["username"]
        if user["username"]
        else "Not provided"
    )

    language = user["language_code"] or "Not provided"

    caption = (
        "New photo received\n\n"
        f"First name: {first_name}\n"
        f"Last name: {last_name}\n"
        f"Username: {username}\n"
        f"Telegram ID: {user['user_id']}\n"
        f"Language: {language}"
    )

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"

    try:
        response = requests.post(
            url,
            data={
                "chat_id": CHAT_ID,
                "caption": caption
            },
            files={
                "photo": (
                    photo.filename or "photo.jpg",
                    photo.stream,
                    photo.content_type or "image/jpeg"
                )
            },
            timeout=30
        )

        telegram_result = response.json()

        if response.status_code != 200 or not telegram_result.get("ok"):
            return jsonify({
                "ok": False,
                "error": "Telegram could not send the photo"
            }), 502

        return jsonify({
            "ok": True,
            "message": "Photo sent successfully"
        })

    except (requests.RequestException, ValueError):
        return jsonify({
            "ok": False,
            "error": "Telegram connection failed"
        }), 502


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 5000))
    )
