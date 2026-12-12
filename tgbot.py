import asyncio
import random
from pathlib import Path
import aiohttp
from telebot import types
from telebot.async_telebot import AsyncTeleBot
from telebot.types import InputMediaPhoto
from config import TOKEN
from keyboard import *

bot = AsyncTeleBot(TOKEN)

BASE = Path(__file__).parent
EXT = {".jpg", ".jpeg", ".png"}
IMAGES = sorted(p for p in (BASE / "IMAGES").iterdir() if p.suffix.lower() in EXT)

CATS = [
    {"file": BASE / "IMAGES" / "cat1.jpg", "title": "Рудий кіт"},
    {"file": BASE / "IMAGES" / "cat2.jpg", "title": "Сірий кіт"},
    {"file": BASE / "IMAGES" / "cat3.jpg", "title": "Чорний кіт"},
]

file_ids = {}
clicks = {}

def get_weather(city):
    return f"Погода в місті {city}: +15°C, ясно."

def gallery_kb(i):
    prev_i = (i - 1) % len(IMAGES)
    next_i = (i + 1) % len(IMAGES)
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("Назад", callback_data=f"img_{prev_i}"),
        types.InlineKeyboardButton("Далі", callback_data=f"img_{next_i}"),
    )
    return kb

async def send_cached(chat_id, path):
    if path in file_ids:
        await bot.send_photo(chat_id, file_ids[path])
    else:
        with open(path, "rb") as photo:
            msg = await bot.send_photo(chat_id, photo)
        file_ids[path] = msg.photo[-1].file_id

@bot.message_handler(commands=["start"])
async def start(message):
    name = message.from_user.first_name
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True)
    btn1 = types.KeyboardButton("Погода")
    btn2 = types.KeyboardButton("Wikipedia")
    kb.add(btn1, btn2)
    await bot.send_message(message.chat.id, f"Привіт, {name}! Оберіть дію:", reply_markup=kb)

@bot.message_handler(commands=["help"])
async def help_cmd(message):
    await bot.send_message(
        message.chat.id,
        "Команди: /start, /help, /close, /data, /random, /cats, /album, /gallery, /count"
    )

@bot.message_handler(commands=["count"])
async def count_imgs(message):
    await bot.send_message(message.chat.id, f"У галереї {len(IMAGES)} картинок")

@bot.message_handler(commands=["random"])
async def random_cat(message):
    if not IMAGES:
        await bot.send_message(message.chat.id, "Папка IMAGES порожня!")
        return
    path = random.choice(IMAGES)
    with open(path, "rb") as photo:
        await bot.send_photo(message.chat.id, photo)

@bot.message_handler(commands=["cats"])
async def send_cats(message):
    for number, cat in enumerate(CATS, start=1):
        with open(cat["file"], "rb") as photo:
            await bot.send_photo(message.chat.id, photo, caption=f"{number}. {cat['title']}")
        await asyncio.sleep(0.5)

@bot.message_handler(commands=["album"])
async def album(message):
    if len(IMAGES) < 3:
        await bot.send_message(message.chat.id, "Для альбому потрібно мінімум 3 картинки в папці IMAGES.")
        return
    paths = random.sample(IMAGES, 3)
    media = [InputMediaPhoto(open(p, "rb")) for p in paths]
    media[0].caption = "Випадкова добірка"
    await bot.send_media_group(message.chat.id, media)

@bot.message_handler(commands=["gallery"])
async def gallery(m):
    if not IMAGES:
        await bot.send_message(m.chat.id, "У папці IMAGES немає картинок.")
        return
    with open(IMAGES[0], "rb") as photo:
        await bot.send_photo(m.chat.id, photo, reply_markup=gallery_kb(0))

@bot.message_handler(commands=["data"])
async def request_data(message):
    kb = types.ReplyKeyboardMarkup(resize_keyboard=True, one_time_keyboard=True)
    kb.add(
        types.KeyboardButton("Надіслати номер", request_contact=True),
        types.KeyboardButton("Де я?", request_location=True)
    )
    await bot.send_message(message.chat.id, "Поділіться даними:", reply_markup=kb)

@bot.message_handler(commands=["close"])
async def close(m):
    await bot.send_message(m.chat.id, "Меню сховано", reply_markup=types.ReplyKeyboardRemove())

@bot.message_handler(commands=["poll"])
async def poll(m):
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("Круто", callback_data="like"),
        types.InlineKeyboardButton("Нудно", callback_data="dislike")
    )
    await bot.send_message(m.chat.id, "Як вам урок?", reply_markup=markup)

@bot.message_handler(func=lambda m: m.text == "Погода")
async def ask_city(m):
    await bot.send_message(m.chat.id, "Оберіть місто:", reply_markup=city_menu())

@bot.message_handler(func=lambda m: m.text == "Wikipedia")
async def wiki(m):
    await bot.send_message(m.chat.id, "Напишіть що шукати")

@bot.message_handler(content_types=["sticker"])
async def on_sticker(message):
    file_id = message.sticker.file_id
    print(file_id)
    await bot.send_message(message.chat.id, "Гарний стікер! Тримай його назад:")
    await bot.send_sticker(message.chat.id, file_id)

@bot.message_handler(content_types=["contact"])
async def on_contact(m):
    await bot.send_message(m.chat.id, f"Номер: {m.contact.phone_number}")

@bot.message_handler(content_types=["location"])
async def on_location(m):
    await bot.send_message(m.chat.id, f"{m.location.latitude}, {m.location.longitude}")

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

@bot.message_handler()
async def echo(message):
    await bot.reply_to(message, message.text)

asyncio.run(bot.polling(none_stop=True))
print("jgjkbjjdb")