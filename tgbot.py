import asyncio
import logging
import random
import re
import uuid
from pathlib import Path
from telebot import types
from telebot.async_telebot import AsyncTeleBot
from telebot.types import InputMediaPhoto
import imaging
import user_storage
from config import TOKEN
from keyboard import *
from states import user_state, user_data, reset, in_state

logging.basicConfig(level=logging.INFO)
bot = AsyncTeleBot(TOKEN)

BASE = Path(__file__).parent
EXT = {".jpg", ".jpeg", ".png"}
IMAGES = sorted(p for p in (BASE / "IMAGES").iterdir() if p.suffix.lower() in EXT) if (BASE / "IMAGES").exists() else []

CATS = [
    {"file": BASE / "IMAGES" / "cat1.jpg", "title": "Рудий кіт"},
    {"file": BASE / "IMAGES" / "cat2.jpg", "title": "Сірий кіт"},
    {"file": BASE / "IMAGES" / "cat3.jpg", "title": "Чорний кіт"},
]

QUESTIONS = [
    {"q": "Столиця України?", "a": "київ"},
    {"q": "2 + 2 = ?", "a": "4"},
    {"q": "Мова, якою ми пишемо бота?", "a": "python"},
    {"q": "Скільки днів у тижні?", "a": "7"},
    {"q": "Скільки фото може бути в одному альбомі?", "a": "10"},
]

quiz = {}
clicks = {}


def button(text):
    """Фильтр для нажатия кнопок Reply-меню."""
    return lambda m: m.text == text


def get_weather(city):
    return f"Погода в місті {city}: +15°C, ясно."


# ------------------------------------------------ Клавиатуры ----
def main_menu_kb():
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    kb.row("Погода", "Wikipedia")
    kb.row("Анкета", "Профіль", "Статистика")
    kb.row("Нова нотатка", "Нотатки")
    return kb


def gallery_kb(i):
    prev_i = (i - 1) % len(IMAGES)
    next_i = (i + 1) % len(IMAGES)
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("Назад", callback_data=f"img_{prev_i}"),
        types.InlineKeyboardButton("Далі", callback_data=f"img_{next_i}"),
    )
    return kb


def notes_inline_kb(notes):
    kb = types.InlineKeyboardMarkup()
    for i, n in enumerate(notes, start=1):
        kb.add(types.InlineKeyboardButton(f"❌ Видалити #{i}", callback_data=f"del_{n['id']}"))
    return kb


def confirm_wipe_kb():
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("Так, видалити", callback_data="wipe_yes"),
        types.InlineKeyboardButton("Ні, залишити", callback_data="wipe_no"),
    )
    return kb


# ------------------------------------------------ Учет сообщений ----
@bot.message_handler(func=lambda m: user_storage.count_message(m.from_user.id, m.from_user.first_name))
async def never_called(m):
    pass


# ------------------------------------------------ Основные команды ----
@bot.message_handler(commands=["start"])
async def start(message):
    uid = message.from_user.id
    reset(uid)
    quiz.pop(uid, None)
    user = user_storage.get_user(uid)
    if user and user["profile"]:
        hello = f"З поверненням, {user['profile']['name']}!"
    else:
        hello = f"Привіт, {message.from_user.first_name}! Я пам'ятаю ваші дані та нотатки."
    await bot.send_message(message.chat.id, f"{hello}\nОберіть дію або введіть /help:", reply_markup=main_menu_kb())


@bot.message_handler(commands=["help"])
async def help_cmd(message):
    await bot.send_message(
        message.chat.id,
        "Команди:\n"
        "/survey — заповнити анкету\n"
        "/profile — мій профіль\n"
        "/note — додати нотатку\n"
        "/notes — список нотаток\n"
        "/stats — моя статистика\n"
        "/deleteme — видалити всі мої дані\n"
        "/quiz — вікторина\n"
        "/cats, /random, /album, /gallery, /count — картинки\n"
        "/data, /poll, /close, /cancel — інше"
    )


@bot.message_handler(commands=["cancel"])
@bot.message_handler(func=button("Скасувати"))
async def cancel(m):
    reset(m.from_user.id)
    quiz.pop(m.from_user.id, None)
    await bot.send_message(m.chat.id, "Діалог скасовано.", reply_markup=main_menu_kb())


@bot.message_handler(commands=["close"])
async def close(m):
    await bot.send_message(m.chat.id, "Меню сховано", reply_markup=types.ReplyKeyboardRemove())


# ------------------------------------------------ Профиль и Статистика ----
@bot.message_handler(commands=["profile"])
@bot.message_handler(func=button("Профіль"))
async def profile(m):
    reset(m.from_user.id)
    p = user_storage.get_user(m.from_user.id)["profile"]
    if not p:
        await bot.send_message(m.chat.id, "Профіль порожній. Заповніть анкету: /survey")
        return
    await bot.send_message(
        m.chat.id,
        f"👤 <b>Ваш профіль:</b>\nІм'я: {p['name']}\nВік: {p['age']}\nМісто: {p['city']}\nХобі: {p['hobby']}",
        parse_mode="HTML"
    )


@bot.message_handler(commands=["stats"])
@bot.message_handler(func=button("Статистика"))
async def stats(m):
    reset(m.from_user.id)
    u = user_storage.get_user(m.from_user.id)
    filled = "заповнена ✅" if u["profile"] else "не заповнена ❌"
    await bot.send_message(
        m.chat.id,
        f"📊 <b>Статистика:</b>\n"
        f"Повідомлень: {u['messages']}\n"
        f"Вперше з нами: {u['joined']}\n"
        f"Нотаток: {len(u['notes'])} / {user_storage.MAX_NOTES}\n"
        f"Рекорд у вікторині: {u.get('quiz_best', 0)} з {len(QUESTIONS)}\n"
        f"Анкета: {filled}",
        parse_mode="HTML"
    )


@bot.message_handler(commands=["deleteme"])
async def deleteme(m):
    reset(m.from_user.id)
    await bot.send_message(
        m.chat.id,
        "Видалити всі ваші дані (профіль, нотатки та статистику)?",
        reply_markup=confirm_wipe_kb()
    )


# ------------------------------------------------ Заметки ----
@bot.message_handler(commands=["note"])
@bot.message_handler(func=button("Нова нотатка"))
async def new_note(m):
    uid = m.from_user.id
    reset(uid)
    user_state[uid] = "ask_note"
    await bot.send_message(m.chat.id, "Напишіть текст нотатки (до 200 символів):", reply_markup=types.ReplyKeyboardRemove())


def notes_view(uid):
    notes = user_storage.get_user(uid)["notes"]
    if not notes:
        return "Нотаток поки немає. Додайте першу: /note", None
    lines = [f"{i}. {n['text']}  ({n['created']})" for i, n in enumerate(notes, start=1)]
    return f"Ваші нотатки ({len(notes)}):\n" + "\n".join(lines), notes_inline_kb(notes)


@bot.message_handler(commands=["notes"])
@bot.message_handler(func=button("Нотатки"))
async def notes(m):
    reset(m.from_user.id)
    text, kb = notes_view(m.from_user.id)
    await bot.send_message(m.chat.id, text, reply_markup=kb)


@bot.message_handler(func=in_state("ask_note"))
async def got_note(m):
    uid = m.from_user.id
    text = m.text.strip()
    if not 1 <= len(text) <= 200:
        await bot.send_message(m.chat.id, "Нотатка має бути від 1 до 200 символів.")
        return
    note = user_storage.add_note(uid, text)
    reset(uid)
    if note is None:
        await bot.send_message(m.chat.id, f"Ліміт {user_storage.MAX_NOTES} нотаток. Видаліть зайві: /notes", reply_markup=main_menu_kb())
        return
    await bot.send_message(m.chat.id, "Нотатку збережено!", reply_markup=main_menu_kb())


# ------------------------------------------------ Анкета (с сохранением в JSON) ----
async def ask_city(chat_id, uid):
    user_state[uid] = "ask_city"
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add("Дніпро", "Київ", "Львів")
    await bot.send_message(chat_id, "Оберіть місто або напишіть своє:", reply_markup=kb)


@bot.message_handler(commands=["survey"])
@bot.message_handler(func=button("Анкета"))
async def survey_start(m):
    uid = m.from_user.id
    reset(uid)
    user_state[uid] = "ask_name"
    user_data[uid] = {}
    await bot.send_message(m.chat.id, "Як вас звати?", reply_markup=types.ReplyKeyboardRemove())


@bot.message_handler(func=in_state("ask_name"))
async def got_name(m):
    if m.text.isdigit():
        await bot.send_message(m.chat.id, "Введіть ім'я текстом!")
        return
    uid = m.from_user.id
    user_data[uid]["name"] = m.text.strip()
    user_state[uid] = "ask_age"
    await bot.send_message(m.chat.id, f"Приємно, {user_data[uid]['name']}! Скільки вам років?")


@bot.message_handler(func=in_state("ask_age"))
async def got_age(m):
    uid = m.from_user.id
    if not m.text.isdigit() or not 5 <= int(m.text) <= 100:
        await bot.send_message(m.chat.id, "Введіть вік числом від 5 до 100")
        return
    user_data[uid]["age"] = int(m.text)
    await ask_city(m.chat.id, uid)


@bot.message_handler(func=in_state("ask_city"))
async def got_city(m):
    if m.text.isdigit():
        await bot.send_message(m.chat.id, "Введіть місто текстом!")
        return
    uid = m.from_user.id
    user_data[uid]["city"] = m.text.strip()
    user_state[uid] = "ask_hobby"
    await bot.send_message(m.chat.id, "Яке ваше хобі?", reply_markup=types.ReplyKeyboardRemove())


@bot.message_handler(func=in_state("ask_hobby"))
async def got_hobby(m):
    if m.text.isdigit():
        await bot.send_message(m.chat.id, "Введіть хобі текстом!")
        return
    uid = m.from_user.id
    user_data[uid]["hobby"] = m.text.strip()
    d = user_data[uid]

    user_storage.set_profile(uid, d)  # Сохраняем анкету в JSON
    text = f"Ім'я: {d['name']}\nВік: {d['age']}\nМісто: {d['city']}\nХобі: {d['hobby']}"
    reset(uid)
    await bot.send_message(m.chat.id, "Анкету збережено в профіль:\n" + text, reply_markup=main_menu_kb())


# ------------------------------------------------ Викторина ----
@bot.message_handler(commands=["quiz"])
async def quiz_start(m):
    reset(m.from_user.id)
    quiz[m.from_user.id] = {"i": 0, "score": 0}
    await bot.send_message(m.chat.id, QUESTIONS[0]["q"], reply_markup=types.ReplyKeyboardRemove())


@bot.message_handler(func=lambda m: m.from_user.id in quiz)
async def quiz_answer(m):
    uid = m.from_user.id
    s = quiz[uid]
    if m.text.strip().lower() == QUESTIONS[s["i"]]["a"]:
        s["score"] += 1
    s["i"] += 1
    if s["i"] < len(QUESTIONS):
        await bot.send_message(m.chat.id, QUESTIONS[s["i"]]["q"])
    else:
        user_storage.update_quiz_score(uid, s["score"])  # Обновляем рекорд
        await bot.send_message(
            m.chat.id,
            f"Кінець! Балів: {s['score']} з {len(QUESTIONS)}",
            reply_markup=main_menu_kb()
        )
        del quiz[uid]


# ------------------------------------------------ Галерея и медиа ----
@bot.message_handler(commands=["count"])
async def count_imgs(message):
    await bot.send_message(message.chat.id, f"У галереї {len(IMAGES)} картинок")


@bot.message_handler(commands=["random"])
async def random_cat(message):
    if not IMAGES:
        await bot.send_message(message.chat.id, "Папка IMAGES порожня.")
        return
    path = random.choice(IMAGES)
    with open(path, "rb") as photo:
        await bot.send_photo(message.chat.id, photo)


@bot.message_handler(commands=["cats"])
async def send_cats(message):
    for number, cat in enumerate(CATS, start=1):
        if cat["file"].exists():
            with open(cat["file"], "rb") as photo:
                await bot.send_photo(message.chat.id, photo, caption=f"{number}. {cat['title']}")
            await asyncio.sleep(0.5)


@bot.message_handler(commands=["album"])
async def album(message):
    if len(IMAGES) < 3:
        await bot.send_message(message.chat.id, "Недостатньо картинок для альбому.")
        return
    paths = random.sample(IMAGES, 3)
    media = [InputMediaPhoto(open(p, "rb")) for p in paths]
    media[0].caption = "Випадкова добірка"
    await bot.send_media_group(message.chat.id, media)


@bot.message_handler(commands=["gallery"])
async def gallery(m):
    if not IMAGES:
        await bot.send_message(m.chat.id, "Папка IMAGES порожня.")
        return
    with open(IMAGES[0], "rb") as photo:
        await bot.send_photo(m.chat.id, photo, reply_markup=gallery_kb(0))


# ------------------------------------------------ Прочие команды и кнопки ----
@bot.message_handler(commands=["data"])
async def request_data(message):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add(
        types.KeyboardButton("Надіслати номер", request_contact=True),
        types.KeyboardButton("Де я?", request_location=True)
    )
    await bot.send_message(message.chat.id, "Поділіться даними:", reply_markup=kb)


@bot.message_handler(commands=["poll"])
async def poll(m):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("Круто", callback_data="like"),
        types.InlineKeyboardButton("Нудно", callback_data="dislike")
    )
    await bot.send_message(m.chat.id, "Як вам урок?", reply_markup=markup)


@bot.message_handler(func=button("Погода"))
async def ask_weather_city(m):
    await bot.send_message(m.chat.id, "Оберіть місто:", reply_markup=city_menu())


@bot.message_handler(func=button("Wikipedia"))
async def wiki(m):
    await bot.send_message(m.chat.id, "Напишіть що шукати")


# ------------------------------------------------ Медиа-контент ----
@bot.message_handler(content_types=["photo", "sticker", "voice", "document", "video"],
                     func=lambda m: m.from_user.id in user_state)
async def only_text(m):
    await bot.send_message(m.chat.id, "Зараз потрібна текстова відповідь. Вихід: /cancel")


@bot.message_handler(content_types=["sticker"])
async def on_sticker(message):
    file_id = message.sticker.file_id
    await bot.send_message(message.chat.id, "Гарний стікер! Тримай його назад:")
    await bot.send_sticker(message.chat.id, file_id)


@bot.message_handler(content_types=["contact"])
async def on_contact(m):
    await bot.send_message(m.chat.id, f"Номер: {m.contact.phone_number}", reply_markup=main_menu_kb())


@bot.message_handler(content_types=["location"])
async def on_location(m):
    await bot.send_message(m.chat.id, f"{m.location.latitude}, {m.location.longitude}", reply_markup=main_menu_kb())


# ------------------------------------------------ Callback-обработчики ----
@bot.callback_query_handler(func=lambda c: c.data.startswith("del_"))
async def on_delete_note(c):
    uid = c.from_user.id
    note_id = int(c.data.split("_")[1])
    user_storage.delete_note(uid, note_id)
    await bot.answer_callback_query(c.id, "Видалено")
    text, kb = notes_view(uid)
    await bot.edit_message_text(text, c.message.chat.id, c.message.message_id, reply_markup=kb)


@bot.callback_query_handler(func=lambda c: c.data in ("wipe_yes", "wipe_no"))
async def on_wipe(c):
    if c.data == "wipe_yes":
        user_storage.delete_user(c.from_user.id)
        reset(c.from_user.id)
        text = "Усі ваші дані видалено."
    else:
        text = "Нічого не видалено."
    await bot.answer_callback_query(c.id)
    await bot.edit_message_text(text, c.message.chat.id, c.message.message_id)


@bot.callback_query_handler(func=lambda c: c.data.startswith("img_"))
async def flip(c):
    i = int(c.data.split("_")[1])
    with open(IMAGES[i], "rb") as photo:
        await bot.edit_message_media(
            types.InputMediaPhoto(photo),
            c.message.chat.id,
            c.message.message_id,
            reply_markup=gallery_kb(i)
        )
    await bot.answer_callback_query(c.id)


@bot.callback_query_handler(func=lambda c: c.data.startswith("city_"))
async def show_weather(c):
    city = c.data.split("_")[1]
    await bot.answer_callback_query(c.id)
    await bot.send_message(c.message.chat.id, get_weather(city))


@bot.callback_query_handler(func=lambda c: c.data == "plus")
async def plus(c):
    n = clicks.get(c.message.message_id, 0) + 1
    clicks[c.message.message_id] = n
    await bot.answer_callback_query(c.id)
    await bot.edit_message_reply_markup(
        c.message.chat.id,
        c.message.message_id,
        reply_markup=counter_kb(n)
    )


@bot.callback_query_handler(func=lambda call: True)
async def on_click(call):
    if call.data == "like":
        await bot.answer_callback_query(call.id, "Дякуємо!")
    elif call.data == "dislike":
        await bot.answer_callback_query(call.id, "Ми виправимось", show_alert=True)
    await bot.send_message(call.message.chat.id, "Відповідь прийнято")


@bot.message_handler(func=lambda m: True)
async def echo(message):
    await bot.reply_to(message, message.text)

DOC_EXT = {".pdf", ".docx", ".xlsx", ".txt", ".csv"}
MAX_DOC_SIZE = 5 * 1024 * 1024  # 5 МБ


def safe_name(original: str) -> str:
    p = Path(original or "file.bin")
    stem = re.sub(r"[^a-zA-Z0-9а-яА-ЯёЁ_-]", "_", p.stem)[:32] or "file"
    ext = re.sub(r"[^a-zA-Z0-9.]", "", p.suffix)[:10]
    return f"{stem}_{uuid.uuid4().hex[:6]}{ext}"


async def download_tg_file(file_id: str) -> bytes:
    info = await bot.get_file(file_id)
    return await bot.download_file(info.file_path)


def store_file(uid: int, name: str, data: bytes) -> Path:
    path = user_storage.user_dir(uid) / name
    path.write_bytes(data)
    return path


@bot.message_handler(commands=["myfiles"])
async def cmd_myfiles(m):
    files = user_storage.get_files(m.from_user.id)
    if not files:
        await bot.reply_to(m, "У тебя пока нет сохранённых файлов.")
        return
    lines = [f"#{f['id']} — {f['orig']} ({f['kind']}, {f['size']} байт)" for f in files]
    await bot.reply_to(m, "Твои файлы:\n" + "\n".join(lines))


@bot.message_handler(commands=["get"])
async def cmd_get(m):
    parts = m.text.split()
    if len(parts) < 2 or not parts[1].isdigit():
        await bot.reply_to(m, "Напиши номер файла, например: /get 1")
        return
    item = user_storage.get_file(m.from_user.id, int(parts[1]))
    if not item:
        await bot.reply_to(m, "Файл не найден.")
        return
    path = user_storage.user_dir(m.from_user.id) / item["name"]
    if not path.exists():
        await bot.reply_to(m, "Файл отсутствует на диске.")
        return
    with open(path, "rb") as f:
        await bot.send_document(m.chat.id, f, visible_file_name=item["orig"])


@bot.message_handler(commands=["del"])
async def cmd_del(m):
    parts = m.text.split()
    if len(parts) < 2 or not parts[1].isdigit():
        await bot.reply_to(m, "Напиши номер файла, например: /del 1")
        return
    if user_storage.del_file(m.from_user.id, int(parts[1])):
        await bot.reply_to(m, f"Файл #{parts[1]} удалён.")
    else:
        await bot.reply_to(m, "Файл с таким номером не найден.")


@bot.message_handler(commands=["clear"])
async def cmd_clear(m):
    count = user_storage.clear_files(m.from_user.id)
    await bot.reply_to(m, f"Удалено файлов: {count}.")


@bot.message_handler(commands=["stats"])
async def cmd_stats(m):
    files = user_storage.get_files(m.from_user.id)
    total_size = sum(f["size"] for f in files)
    await bot.reply_to(m, f"Всего файлов: {len(files)}\nОбщий размер: {total_size} байт")


@bot.message_handler(content_types=["photo"])
async def on_photo(m):
    ph = m.photo[-1]
    data = await download_tg_file(ph.file_id)
    name = safe_name("photo.jpg")
    store_file(m.from_user.id, name, data)
    item = user_storage.add_file(m.from_user.id, "photo", name, "photo.jpg", len(data))
    await bot.reply_to(
        m,
        f"Фото сохранено под номером #{item['id']}. Выбери эффект:",
        reply_markup=effects_kb(item["id"]),
    )


@bot.message_handler(content_types=["document"])
async def on_document(m):
    doc = m.document
    ext = Path(doc.file_name or "").suffix.lower()
    if ext not in DOC_EXT:
        await bot.reply_to(m, f"Разрешены только форматы: {', '.join(DOC_EXT)}")
        return
    if doc.file_size and doc.file_size > MAX_DOC_SIZE:
        await bot.reply_to(m, "Файл слишком большой (максимум 5 МБ).")
        return
    data = await download_tg_file(doc.file_id)
    name = safe_name(doc.file_name)
    store_file(m.from_user.id, name, data)
    item = user_storage.add_file(m.from_user.id, "document", name, doc.file_name, len(data))
    await bot.reply_to(m, f"Документ сохранён под номером #{item['id']}.")


@bot.message_handler(content_types=["voice"])
async def on_voice(m):
    data = await download_tg_file(m.voice.file_id)
    name = safe_name("voice.ogg")
    store_file(m.from_user.id, name, data)
    item = user_storage.add_file(m.from_user.id, "voice", name, "voice.ogg", len(data))
    await bot.reply_to(m, f"Голосовое сохранено под номером #{item['id']}.")


@bot.message_handler(content_types=["video", "audio", "sticker"])
async def on_unsupported(m):
    await bot.reply_to(m, "Видео, аудио и стикеры пока не поддерживаются.")


@bot.callback_query_handler(func=lambda c: c.data.startswith("fx_"))
async def on_effect(c):
    _, kind, fid_str = c.data.split("_")
    item = user_storage.get_file(c.from_user.id, int(fid_str))
    if not item:
        await bot.answer_callback_query(c.id, "Файл не найден", show_alert=True)
        return
    path = user_storage.user_dir(c.from_user.id) / item["name"]
    if not path.exists():
        await bot.answer_callback_query(c.id, "Файл отсутствует на диске", show_alert=True)
        return

    await bot.answer_callback_query(c.id, "Обрабатываю...")
    funcs = {
        "gray": imaging.gray,
        "thumb": imaging.thumbnail,
        "mark": imaging.watermark,
        "rot": imaging.rotate_90,
    }
    func = funcs.get(kind)
    if func:
        result = await asyncio.to_thread(func, path)
        await bot.send_photo(c.message.chat.id, result)

async def main():
    logging.info("Бот запущено. Користувачів у файлі: %d", len(user_storage.users))
    await bot.polling(non_stop=True)


if __name__ == "__main__":
    asyncio.run(main())