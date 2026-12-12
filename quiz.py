QUESTIONS = [
    {"q": "Столиця України?", "a": "київ"},
    {"q": "2 + 2 = ?", "a": "4"},
    {"q": "Мова, якою ми пишемо бота?", "a": "python"},
]
quiz = {}
 
@bot.message_handler(commands=["quiz"])
async def quiz_start(m):
    quiz[m.from_user.id] = {"i": 0, "score": 0}
    await bot.send_message(m.chat.id, QUESTIONS[0]["q"])

@bot.message_handler(func=lambda m: m.from_user.id in quiz)
async def quiz_answer(m):
    s = quiz[m.from_user.id]
    if m.text.strip().lower() == QUESTIONS[s["i"]]["a"]:
        s["score"] += 1
    s["i"] += 1
    if s["i"] < len(QUESTIONS):
        await bot.send_message(m.chat.id, QUESTIONS[s["i"]]["q"])
    else:
        await bot.send_message(m.chat.id, f"Кінець! Балів: {s['score']} з {len(QUESTIONS)}")
        del quiz[m.from_user.id]