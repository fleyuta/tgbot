from config import TOKEN
from telebot import types
import telebot
from keyboard import main_menu, city_menu

bot = telebot.TeleBot(TOKEN)

def get_weather(city):
    return f"Погода в місті {city}: +15°C, ясно."

@bot.message_handler(commands=["start"])
def start(message):
    name = message.from_user.first_name
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn1 = types.KeyboardButton("Погода")
    btn2 = types.KeyboardButton("Wikipedia")
    kb.add(btn1, btn2)
    bot.send_message(message.chat.id, f"Привіт, {name}! Оберіть дію:", reply_markup=kb)

@bot.message_handler(commands=["help"])
def help_cmd(message):
    bot.send_message(message.chat.id, "Команди: /start, /help, /close, /data")

@bot.message_handler(commands=["data"])
def request_data(message):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add(
        types.KeyboardButton("Надіслати номер", request_contact=True),
        types.KeyboardButton("Де я?", request_location=True)
    )
    bot.send_message(message.chat.id, "Поділіться даними:", reply_markup=kb)

@bot.message_handler(commands=["close"])
def close(m):
    bot.send_message(m.chat.id, "Меню сховано", reply_markup=types.ReplyKeyboardRemove())

@bot.message_handler(content_types=["sticker"])
def on_sticker(message):
    file_id = message.sticker.file_id
    print(file_id)
    bot.send_message(message.chat.id, "Гарний стікер! Тримай його назад:")
    bot.send_sticker(message.chat.id, file_id)

@bot.message_handler(func=lambda m: m.text == "Погода")
def weather(m):
    bot.send_message(m.chat.id, get_weather("Дніпро"))

@bot.message_handler(func=lambda m: m.text == "Wikipedia")
def wiki(m):
    bot.send_message(m.chat.id, "Напишіть що шукати")

@bot.message_handler(content_types=["contact"])
def on_contact(m):
    bot.send_message(m.chat.id, f"Номер: {m.contact.phone_number}")

@bot.message_handler(content_types=["location"])
def on_location(m):
    bot.send_message(m.chat.id, f"{m.location.latitude}, {m.location.longitude}")

@bot.callback_query_handler(func=lambda call: True)
def on_click(call):
    if call.data == "like":
        bot.answer_callback_query(call.id, "Дякуємо!")
    elif call.data == "dislike":
        bot.answer_callback_query(call.id, "Ми виправимось", show_alert=True)
 
    bot.send_message(call.message.chat.id, "Відповідь прийнято")
    
CITIES = ["Дніпро", "Київ", "Львів", "Одеса", "Харків"]
 
def cities_markup():
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = [types.InlineKeyboardButton(c, callback_data=f"city_{c}") for c in CITIES]
    markup.add(*buttons)
    return markup
 
@bot.callback_query_handler(func=lambda c: c.data.startswith("city_"))
def on_city(c):
    city = c.data.split("_")[1]
    bot.answer_callback_query(c.id)
    bot.send_message(c.message.chat.id, get_weather(city))

@bot.message_handler(commands=["start"])
def start(m):
    bot.send_message(m.chat.id, "Головне меню", reply_markup=main_menu())
 
@bot.message_handler(func=lambda m: m.text == "Погода")
def ask_city(m):
    bot.send_message(m.chat.id, "Оберіть місто:", reply_markup=city_menu())
 
@bot.callback_query_handler(func=lambda c: c.data.startswith("city_"))
def show_weather(c):
    bot.answer_callback_query(c.id)
    bot.send_message(c.message.chat.id, get_weather(c.data[5:]))

@bot.message_handler()
def echo(message):
    bot.reply_to(message, message.text)

bot.polling(none_stop=True)