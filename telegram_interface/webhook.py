import os
import time
import traceback
import requests
import threading

from dotenv import load_dotenv
from flask import request, jsonify
from application.financial_assistant import FinancialAssistant

load_dotenv()

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN")
SECRET_TOKEN = os.environ.get("TELEGRAM_SECRET_TOKEN")
TELEGRAM_API_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"

financial_assistant = FinancialAssistant()
processed_updates = set()


def telegram_webhook():
    incoming_token = request.headers.get("X-Telegram-Bot-Api-Secret-Token")

    if incoming_token != SECRET_TOKEN:
        return jsonify({"error": "Unauthorized"}), 403

    payload = request.get_json()
    update_id = payload.get("update_id")

    if update_id in processed_updates:
        return jsonify({"status": "duplicate ignored"}), 200

    processed_updates.add(update_id)

    if len(processed_updates) > 1000:
        processed_updates.clear()

    threading.Thread(target=process_update, args=(payload,)).start()

    return jsonify({"status": "success"}), 200


def process_update(update: dict):
    """
    Processes a Telegram update outside the webhook request.

    Telegram-specific responsibilities remain here:
    - Extract Telegram message
    - Send typing indicator
    - Stream response to Telegram
    - Edit Telegram messages
    """

    message = update.get("message")

    if not message:
        return

    chat_id = message["chat"]["id"]
    username = message["chat"].get("first_name", "User")
    text = message.get("text", "")

    # Debug logging
    print("\n" + "=" * 50)
    print("📥 INCOMING TELEGRAM MESSAGE")
    print("=" * 50)
    print(f"👤 User Name : {username}")
    print(f"🆔 Chat ID   : {chat_id}")
    print(f"💬 Message   : {text}")
    print("=" * 50 + "\n")

    send_chat_action(chat_id, "typing")

    accumulated_text = ""
    last_sent_text = ""
    message_id = None
    last_edit_time = time.time()

    edit_interval = 0.4
    min_char_delta = 12

    is_first = text == "/start"

    try:
        # Application Layer
        response_stream = financial_assistant.process(
            chat_id=chat_id,
            username=username,
            message=text,
            is_first_message=is_first,
        )

        for chunk in response_stream:

            accumulated_text += str(chunk)
            current_time = time.time()

            # First chunk
            if message_id is None and accumulated_text.strip():

                response = send_message(
                    chat_id,
                    accumulated_text + " ▌",
                )

                if response and "result" in response:
                    message_id = response["result"]["message_id"]
                    last_sent_text = accumulated_text

                last_edit_time = current_time
                continue

            # Adaptive streaming updates
            time_passed = (
                current_time - last_edit_time
            ) >= edit_interval

            has_new_content = (
                len(accumulated_text) - len(last_sent_text)
            ) >= min_char_delta

            if (
                message_id
                and time_passed
                and has_new_content
            ):
                edit_message(
                    chat_id,
                    message_id,
                    accumulated_text + " ▌",
                )

                last_sent_text = accumulated_text
                last_edit_time = current_time

        # Final response
        if message_id and accumulated_text.strip():

            edit_message(
                chat_id,
                message_id,
                accumulated_text,
            )

        elif not message_id and accumulated_text.strip():

            send_message(
                chat_id,
                accumulated_text,
            )

        # Debug logging
        print("\n" + "=" * 50)
        print("📤 FINAL RESPONSE SENT TO TELEGRAM")
        print("=" * 50)
        print(accumulated_text.strip())
        print("=" * 50 + "\n")

    except Exception as e:

        print("\n" + "=" * 50)
        print(f"❌ ERROR DURING PROCESSING: {e}")
        traceback.print_exc()
        print("=" * 50 + "\n")

        fallback = (
            accumulated_text
            if accumulated_text.strip()
            else "Sorry, an error occurred while processing your request."
        )

        if message_id:
            edit_message(
                chat_id,
                message_id,
                fallback,
            )
        else:
            send_message(
                chat_id,
                fallback,
            )


def edit_message(chat_id: int, message_id: int, text: str):
    """Edits an existing Telegram message with safety error handling."""
    url = f"{TELEGRAM_API_URL}/editMessageText"
    data = {
        "chat_id": chat_id,
        "message_id": message_id,
        "text": text,
    }
    try:
        res = requests.post(url, json=data, timeout=3)
        res.raise_for_status()
    except requests.RequestException as e:
        # Ignore common harmless Telegram rate-limit / identical-text errors during fast streaming
        pass


def send_chat_action(chat_id: int, action: str = "typing"):
    url = f"{TELEGRAM_API_URL}/sendChatAction"
    try:
        requests.post(url, json={"chat_id": chat_id, "action": action})
    except requests.RequestException as e:
        print(f"Failed to send chat action: {e}")


def send_message(chat_id: int, text: str) -> dict:
    url = f"{TELEGRAM_API_URL}/sendMessage"
    try:
        res = requests.post(url, json={"chat_id": chat_id, "text": text})
        res.raise_for_status()
        return res.json()
    except requests.RequestException as e:
        print(f"Failed to send message: {e}")
        return {}

