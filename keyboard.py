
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
