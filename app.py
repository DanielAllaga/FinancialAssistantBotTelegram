from flask import Flask
from telegram_interface.webhook import telegram_webhook

app = Flask(__name__)

app.add_url_rule(
    "/webhook",
    view_func=telegram_webhook,
    methods=["POST"],
)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)