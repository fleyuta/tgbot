from states import user_state, user_data, reset, in_state

@bot.message_handler(commands=["start"])
async def start(m):
    uid = m.from_user.id
    user_state[uid] = "ask_name"
    user_data[uid] = {}
    await bot.send_message(m.chat.id, "Як вас звати?")

@bot.message_handler(commands=["cancel"])
async def cancel(m):
    reset(m.from_user.id)
    await bot.send_message(m.chat.id, "Діалог скасовано. Щоб почати знову: /start")

@bot.message_handler(func=in_state("ask_name"))
async def got_name(m):
    uid = m.from_user.id
    user_data[uid]["name"] = m.text
    user_state[uid] = "ask_age"
    await bot.send_message(m.chat.id, f"Приємно, {m.text}! Скільки вам років?")

@bot.message_handler(func=in_state("ask_age"))
async def got_age(m):
    uid = m.from_user.id
    if not m.text.isdigit() or not 5 <= int(m.text) <= 100:
        await bot.send_message(m.chat.id, "Введіть вік числом від 5 до 100")
        return
    user_data[uid]["age"] = int(m.text)
    user_state[uid] = "ask_city"
    await bot.send_message(m.chat.id, "З якого ви міста?")

@bot.message_handler(func=in_state("ask_city"))
async def got_city(m):
    uid = m.from_user.id
    user_data[uid]["city"] = m.text
    d = user_data[uid]
    text = f"Ім'я: {d['name']}\nВік: {d['age']}\nМісто: {d['city']}"
    await bot.send_message(m.chat.id, "Анкета готова:\n" + text)
    reset(uid)
