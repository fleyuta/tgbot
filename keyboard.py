import telebot
from telebot import types


DOCS_URL = "https://core.telegram.org/bots/api"
 
@bot.message_handler(commands=["poll"])
def poll(m):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("Круто", callback_data="like"),
        types.InlineKeyboardButton("Нудно", callback_data="dislike"))
    url_btn = types.InlineKeyboardButton("Документація", url=DOCS_URL)
    markup.add(url_btn)
    bot.send_message(m.chat.id, "Як вам урок?", reply_markup=markup)
    
clicks = {}
 
def counter_kb(n):
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(f"Натиснуто: {n}", callback_data="plus"))
    return kb
 
@bot.callback_query_handler(func=lambda c: c.data == "plus")
def plus(c):
    n = clicks.get(c.message.message_id, 0) + 1
    clicks[c.message.message_id] = n
    bot.answer_callback_query(c.id)
    bot.edit_message_reply_markup(c.message.chat.id, c.message.message_id,
                                  reply_markup=counter_kb(n))
 
def main_menu():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("Погода", "Wikipedia")
    kb.add("Допомога")
    return kb
 
def city_menu():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(types.InlineKeyboardButton("Дніпро", callback_data="city_Дніпро"),
           types.InlineKeyboardButton("Київ", callback_data="city_Київ"))
    return kb
