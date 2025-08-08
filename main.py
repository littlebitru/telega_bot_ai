import telebot
import requests

import os

TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
TOGETHER_API_KEY = os.environ.get("TOGETHER_API_KEY")

bot = telebot.TeleBot(TELEGRAM_TOKEN)

# История сообщений для каждого пользователя
user_histories = {}

# === Запрос в Together API ===
def together_chat(messages):
    url = "https://api.together.xyz/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "meta-llama/Llama-3-8b-chat-hf",  # можешь заменить на другую модель
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 512
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"]
    except Exception as e:
        return f"Ошибка при запросе к Together API: {e}"


# === Обработка сообщений ===
@bot.message_handler(func=lambda m: True)
def handle_message(message):
    user_id = message.chat.id
    text = message.text

    if user_id not in user_histories:
        user_histories[user_id] = [
            {"role": "system", "content": "Ты дружелюбный помощник."}
        ]

    user_histories[user_id].append({"role": "user", "content": text})

    reply = together_chat(user_histories[user_id])

    user_histories[user_id].append({"role": "assistant", "content": reply})
    bot.send_message(user_id, reply)


print("Бот запущен...")
bot.polling(none_stop=True)