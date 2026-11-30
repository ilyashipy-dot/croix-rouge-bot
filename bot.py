import os
import json
import telebot
from telebot import types

TOKEN = os.getenv("BOT_TOKEN", "9013561257:AAHwCAKWS5SDrqyN94AjkWL8T4Ba25LEafk")
bot = telebot.TeleBot(TOKEN)

def load_catalog():
    try:
        with open("catalog.json", "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        print(f"Ошибка загрузки JSON: {e}")
        return {}

def main_menu():
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("Каталог"))
    markup.add(types.KeyboardButton("Доставка"), types.KeyboardButton("Менеджер"))
    return markup

@bot.message_handler(commands=["start"])
def start(message):
    bot.send_message(
        message.chat.id,
        "Привет! Это магазин **CROIX rouge**.\nВыбирай вещи в каталоге.",
        parse_mode="Markdown",
        reply_markup=main_menu()
    )

@bot.message_handler(func=lambda m: m.text == "Каталог")
def show_catalog(message):
    catalog = load_catalog()
    if not catalog:
        bot.send_message(message.chat.id, "Каталог пуст.")
        return
    markup = types.InlineKeyboardMarkup()
    for key, item in catalog.items():
        markup.add(types.InlineKeyboardButton(text=f"{item['title']} — {item['price']}", callback_data=f"item:{key}"))
    bot.send_message(message.chat.id, "Выбери вещь:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: True)
def callback_handler(call):
    if call.data.startswith("item:"):
        key = call.data.split(":")[1]
        catalog = load_catalog()
        item = catalog.get(key)
        if not item:
            return
        
        markup = types.InlineKeyboardMarkup()
        for sz in item.get("sizes", []):
            markup.add(types.InlineKeyboardButton(text=sz, callback_data="buy"))
            
        text = f"**{item['title']}**\nЦена: {item['price']}\n{item['desc']}"
        bot.send_photo(call.message.chat.id, item["photo"], caption=text, parse_mode="Markdown", reply_markup=markup)
        bot.answer_callback_query(call.id)
    elif call.data == "buy":
        bot.answer_callback_query(call.id, "Напиши менеджеру для заказа!")

@bot.message_handler(func=lambda m: m.text == "Доставка")
def delivery(m):
    bot.send_message(m.chat.id, "Доставка согласуется в личке.")

@bot.message_handler(func=lambda m: m.text == "Менеджер")
def manager(m):
    bot.send_message(m.chat.id, "Пиши сюда: @YABUJINN")

bot.infinity_polling()
