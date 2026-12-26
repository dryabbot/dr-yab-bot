
import os
import requests
from flask import Flask, request, abort

TOKEN = os.getenv("BALE_BOT_TOKEN")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")
RENDER_URL = os.getenv("RENDER_EXTERNAL_URL")

if not TOKEN:
    raise RuntimeError("BALE_BOT_TOKEN is not set")

if not WEBHOOK_SECRET:
    raise RuntimeError("WEBHOOK_SECRET is not set")

if not RENDER_URL:
    raise RuntimeError("RENDER_EXTERNAL_URL is not set")

BASE_URL = f"https://tapi.bale.ai/bot{TOKEN}"
WEBHOOK_URL = f"{RENDER_URL.rstrip('/')}/webhook/{WEBHOOK_SECRET}"

app = Flask(__name__)
user_states = {}


def send_message(chat_id, text):
    try:
        response = requests.post(
            f"{BASE_URL}/sendMessage",
            json={
                "chat_id": chat_id,
                "text": text
            },
            timeout=20
        )
        response.raise_for_status()
        print("Message sent")
    except requests.RequestException as error:
        print("Send error:", error)


def handle_message(message):
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    text = (message.get("text") or "").strip()

    if chat_id is None or not text:
        return

    if text == "/start":
        user_states[chat_id] = "specialty"
        send_message(
            chat_id,
            "سلام! به دکتریاب خوش آمدید.\n\n"
            "برای جستجوی پزشک، ابتدا تخصص موردنظر را بنویسید.\n"
            "مثلاً: قلب و عروق"
        )
        return

    if text == "/help":
        send_message(
            chat_id,
            "برای شروع جستجو، دستور /start را ارسال کنید."
        )
        return

    state = user_states.get(chat_id)

    if state == "specialty":
        user_states[chat_id] = {
            "step": "city",
            "specialty": text
        }
        send_message(
            chat_id,
            "تخصص ثبت شد: " + text +
            "\n\nحالا نام شهر موردنظر را بنویسید."
        )
        return

    if isinstance(state, dict) and state.get("step") == "city":
        specialty = state["specialty"]
        city = text

        user_states.pop(chat_id, None)

        send_message(
            chat_id,
            "درخواست جستجوی شما ثبت شد:\n\n"
            "تخصص: " + specialty +
            "\nشهر: " + city +
            "\n\n"
            "بانک اطلاعات پزشکان هنوز به سامانه متصل نشده است. "
            "این بخش در مرحله بعد تکمیل می‌شود.\n\n"
            "برای جستجوی جدید /start را بزنید."
        )
        return

    send_message(
        chat_id,
        "برای شروع جستجوی پزشک، /start را ارسال کنید."
    )


@app.route("/", methods=["GET"])
def home():
    return "DrYab Bot is running", 200


@app.route("/webhook/" + WEBHOOK_SECRET, methods=["POST"])
def webhook():
    update = request.get_json(silent=True)

    if not isinstance(update, dict):
        abort(400)

    message = update.get("message")

    if message:
        try:
            handle_message(message)
        except Exception as error:
            print("Message handling error:", error)

    return "OK", 200


def register_webhook():
    try:
        response = requests.post(
            f"{BASE_URL}/setWebhook",
            json={"url": WEBHOOK_URL},
            timeout=20
        )
        response.raise_for_status()
        result = response.json()
        print("Webhook registration:", result)
    except Exception as error:
        print("Webhook registration error:", error)


register_webhook()


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.getenv("PORT", 10000))
    )
