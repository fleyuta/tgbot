from config import TOKEN
from telebot import types
import telebot

bot = telebot.TeleBot(TOKEN)


@bot.message_handler(commands=["start"])
def start(message):
    name = message.from_user.first_name
    bot.send_message(message.chat.id, f"Привіт, {name}!")

@bot.message_handler(commands=["help"])
def help_cmd(message):
    bot.send_message(message.chat.id, "Команди: /start, /help")


@bot.message_handler(content_types=["sticker"])
def on_stiker(message):
    file_id = message.sticker.file_id
    print(file_id)
    bot.send_message(message.chat.id, "Гарний стікер! Тримай його назад:")
    bot.send_sticker(message.chat.id, file_id)

@bot.message_handler(commands=["start"])
def start(message):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn1 = types.KeyboardButton("Погода")
    btn2 = types.KeyboardButton("Wikipedia")
    kb.add(btn1. btn2)
    bot.send_message(message.chat.id, "Оберіть дію:", reply_markup=kb)
    
@bot.message_handler()
def echo(message):
    bot.reply_to(message.chat.id ,message.text)

bot.polling(none_stop=True)
