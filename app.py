import os
import sqlite3
import requests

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

    user = connection.execute(
        """
        SELECT user_id, first_name, last_name,
               username, language_code
        FROM users
        WHERE token = ?
        """,
        (token,)
    ).fetchone()

    connection.close()
    return user


@app.route("/")
def home():
    return send_from_directory(".", "camera.html")


@app.route("/send-photo", methods=["POST"])
def send_photo():

    if not BOT_TOKEN or not CHAT_ID:
        return jsonify({
            "ok": False,
            "error": "Server configuration missing"
        }), 500

    # Get the personal token
    token = request.form.get("token")

    if not token:
        return jsonify({
            "ok": False,
            "error": "User token missing"
        }), 400

    # Find the Telegram user
    try:
        user = get_user(token)
    except sqlite3.Error:
        return jsonify({
            "ok": False,
            "error": "Database error"
        }), 500

    if user is None:
        return jsonify({
            "ok": False,
            "error": "Invalid user token"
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

    url = (
        f"https://api.telegram.org/bot"
        f"{BOT_TOKEN}/sendPhoto"
    )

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
