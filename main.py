# main.py
import os
import time
import logging
import requests
import telebot

# --- Берём токены из окружения ---
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TOGETHER_API_KEY = os.getenv("TOGETHER_API_KEY")

if not TELEGRAM_TOKEN:
    raise SystemExit("ERROR: переменная окружения TELEGRAM_TOKEN не задана.")
if not TOGETHER_API_KEY:
    raise SystemExit("ERROR: переменная окружения TOGETHER_API_KEY не задана.")

# Инициализация бота
bot = telebot.TeleBot(TELEGRAM_TOKEN)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# Храним историю для каждого пользователя (в памяти)
user_histories = {}

# Функция запроса к Together.ai
def together_chat(messages, model="mistralai/Mixtral-8x7B-Instruct-v0.1", max_tokens=512, temperature=0.7):
    url = "https://api.together.xyz/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {TOGETHER_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens
    }
    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        # Обычно ответ в data["choices"][0]["message"]["content"]
        if "choices" in data and data["choices"]:
            choice = data["choices"][0]
            # безопасно получить текст
            msg = ""
            if isinstance(choice.get("message"), dict):
                msg = choice["message"].get("content", "")
            else:
                msg = choice.get("text") or choice.get("message") or ""
            return (msg or "").strip()
        return "Извини, не получил ответа от модели."
    except Exception as e:
        logging.exception("Ошибка при запросе к Together API")
        return None  # вернём None, чтобы обработать выше

# Команды
@bot.message_handler(commands=["start", "help"])
def cmd_start(msg):
    bot.reply_to(msg, "Привет! Я бот на Together.ai. Просто напиши сообщение.")

# Обработка всех текстовых сообщений
@bot.message_handler(func=lambda m: True, content_types=['text'])
def handle_message(message):
    user_id = message.chat.id
    text = message.text or ""
    logging.info(f"Получено от {user_id}: {text}")

    if user_id not in user_histories:
        user_histories[user_id] = [{"role": "system", "content": "Ты дружелюбный помощник."}]

    user_histories[user_id].append({"role": "user", "content": text})

    # Запрос к Together
    reply = together_chat(user_histories[user_id])
    if reply is None:
        # Если Together упал, вернём вежливую заглушку (бот не должен падать)
        reply = "Извините, сервис ИИ временно недоступен. Попробуйте чуть позже."

    user_histories[user_id].append({"role": "assistant", "content": reply})
    bot.send_message(user_id, reply)

# Перезапуск polling в цикле — чтобы бот автоматически рестартовал при исключениях
if name == "__main__":
    logging.info("Запуск бота...")
    while True:
        try:
            bot.polling(none_stop=True)
        except Exception:
            logging.exception("Polling упал — перезапуск через 5 секунд")
            time.sleep(5)