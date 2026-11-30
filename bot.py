import os
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
import telebot
from telebot import types

BOT_TOKEN = "9013561257:AAHwCAKWS5SDrqyN94AjkWL8T4Ba25LEafk"
ADMIN_CHAT_ID = 1071056669
MANAGER_USERNAME = "YABUJINN"

bot = telebot.TeleBot(BOT_TOKEN)

CATALOG = {
    "hoodie": {
        "title": "Худи CROIX rouge Архив",
        "price": "4 500 ₽",
        "sizes": ["M", "L", "XL"],
        "desc": "Плотный футер, оверсайз-крой, архивный принт."
    },
    "pants": {
        "title": "Широкие джинсы Baggy",
        "price": "5 200 ₽",
        "sizes": ["30", "32", "34"],
        "desc": "Свободная посадка в стиле 2000-х, плотный деним."
    }
}

user_choice = {}


class HealthHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"OK")

    def log_message(self, format, *args):
        return


def start_health_server():
    port = int(os.environ.get("PORT", "10000"))
    server = HTTPServer(("0.0.0.0", port), HealthHandler)
    server.serve_forever()


def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("Каталог"))
    markup.add(types.KeyboardButton("Доставка"), types.KeyboardButton("Менеджер"))
    return markup


@bot.message_handler(commands=["start"])
def start(message):
    text = (
        "Привет! Это магазин **CROIX rouge**.\n\n"
        "Выбери вещь в **Каталоге**, укажи размер и отправь заявку — "
        "после этого мы согласуем оплату и доставку в личке."
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown", reply_markup=main_menu())


@bot.message_handler(func=lambda m: m.text == "Каталог")
def show_catalog(message):
    markup = types.InlineKeyboardMarkup()
    for key, item in CATALOG.items():
        markup.add(
            types.InlineKeyboardButton(
                text=f"{item['title']} — {item['price']}",
                callback_data=f"item:{key}"
            )
        )
    bot.send_message(message.chat.id, "Выбери вещь:", reply_markup=markup)


@bot.message_handler(func=lambda m: m.text == "Доставка")
def show_delivery(message):
    text = (
        "**Доставка и оплата:**\n\n"
        "— Оплата согласовывается в личке после подтверждения заказа.\n"
        "— Отправка СДЭК, Почтой России или встреча по договорённости."
    )
    bot.send_message(message.chat.id, text, parse_mode="Markdown")


@bot.message_handler(func=lambda m: m.text == "Менеджер")
def show_manager(message):
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Написать менеджеру", url=f"https://t.me/{MANAGER_USERNAME}"))
    bot.send_message(message.chat.id, "Напиши по вопросам размеров, наличия и заказа:", reply_markup=markup)


@bot.callback_query_handler(func=lambda call: True)
def callbacks(call):
    chat_id = call.message.chat.id
    data = call.data

    if data.startswith("item:"):
        item_key = data.split(":")[1]
        item = CATALOG.get(item_key)
        if not item:
            return

        user_choice[chat_id] = {
            "item_key": item_key,
            "title": item["title"],
            "price": item["price"]
        }

        markup = types.InlineKeyboardMarkup()
        markup.add(*[
            types.InlineKeyboardButton(text=sz, callback_data=f"size:{sz}")
            for sz in item["sizes"]
        ])

        bot.send_message(
            chat_id,
            f"**{item['title']}**\nЦена: **{item['price']}**\n{item['desc']}\n\nВыбери размер:",
            parse_mode="Markdown",
            reply_markup=markup
        )
        bot.answer_callback_query(call.id)

    elif data.startswith("size:"):
        size = data.split(":")[1]
        choice = user_choice.get(chat_id)
        if not choice:
            bot.answer_callback_query(call.id, "Сначала выбери товар")
            return

        choice["size"] = size

        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("Отправить заявку", callback_data="send_order"))

        bot.send_message(
            chat_id,
            f"Выбрано: **{choice['title']}**\nРазмер: **{size}**\nЦена: **{choice['price']}**\n\nНажми кнопку ниже, чтобы отправить заявку:",
            parse_mode="Markdown",
            reply_markup=markup
        )
        bot.answer_callback_query(call.id)

    elif data == "send_order":
        choice = user_choice.get(chat_id)
        if not choice:
            bot.answer_callback_query(call.id, "Выбор не найден, открой Каталог")
            return

        buyer = call.from_user
        buyer_tag = f"@{buyer.username}" if buyer.username else f"ID {buyer.id}"
        size = choice.get("size", "не указан")

        order_text = (
            "📦 **Новая заявка из бота!**\n\n"
            f"Клиент: {buyer.first_name} ({buyer_tag})\n"
            f"Товар: {choice['title']}\n"
            f"Размер: {size}\n"
            f"Цена: {choice['price']}"
        )

        try:
            bot.send_message(ADMIN_CHAT_ID, order_text, parse_mode="Markdown")
        except Exception:
            pass

        markup = types.InlineKeyboardMarkup()
        markup.add(types.InlineKeyboardButton("Перейти к оплате в личке", url=f"https://t.me/{MANAGER_USERNAME}"))

        bot.send_message(
            chat_id,
            f"Заявка отправлена! Нажми кнопку ниже, чтобы написать и согласовать оплату:\n\n**{choice['title']}** (размер {size}) — **{choice['price']}**",
            parse_mode="Markdown",
            reply_markup=markup
        )
        bot.answer_callback_query(call.id, "Заявка отправлена!")


threading.Thread(target=start_health_server, daemon=True).start()
print("Бот запущен...")
bot.polling(none_stop=True)
