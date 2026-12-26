
import os
import time
import requests

TOKEN = os.getenv("BALE_BOT_TOKEN")

if not TOKEN:
    raise RuntimeError("BALE_BOT_TOKEN is not set")

BASE_URL = f"https://tapi.bale.ai/bot{TOKEN}"

user_states = {}


def send_message(chat_id, text):
    url = f"{BASE_URL}/sendMessage"

    try:
        requests.post(
            url,
            json={
                "chat_id": chat_id,
                "text": text
            },
            timeout=20
        )
    except requests.RequestException as error:
        print("Send error:", error)


def handle_message(message):
    chat_id = message["chat"]["id"]
    text = (message.get("text") or "").strip()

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


def main():
    offset = None

    print("DrYab Bale Bot is running...")

    while True:
        try:
            params = {
                "timeout": 25,
                "limit": 100
            }

            if offset is not None:
                params["offset"] = offset

            response = requests.get(
                f"{BASE_URL}/getUpdates",
                params=params,
                timeout=35
            )

            data = response.json()

            if not data.get("ok"):
                print("API error:", data)
                time.sleep(5)
                continue

            for update in data.get("result", []):
                offset = update["update_id"] + 1

                message = update.get("message")

                if message:
                    handle_message(message)

        except Exception as error:
            print("Error:", error)
            time.sleep(5)


if __name__ == "__main__":
    main()
