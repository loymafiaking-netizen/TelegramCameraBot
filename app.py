import os
from flask import Flask, request, jsonify, send_from_directory
import requests

app = Flask(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN")
CHAT_ID = os.getenv("CHAT_ID")


@app.route("/")
def home():
    return send_from_directory(".", "camera.html")


@app.route("/send-photo", methods=["POST"])
def send_photo():

    if not BOT_TOKEN or not CHAT_ID:
        return jsonify({"error": "Server configuration missing"}), 500

    photo = request.files.get("photo")

    if photo is None:
        return jsonify({"error": "No photo"}), 400

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"

    try:
        response = requests.post(
            url,
            data={"chat_id": CHAT_ID},
            files={
                "photo": (
                    photo.filename,
                    photo.stream,
                    photo.content_type
                )
            },
            timeout=30
        )

        return jsonify(response.json()), response.status_code

    except requests.RequestException:
        return jsonify({"error": "Telegram connection failed"}), 502


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))