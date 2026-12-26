import telebot
from telebot import *
from images import IMAGES
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton


DOCS_URL = "https://core.telegram.org/bots/api"
 


    
clicks = {}
 
def counter_kb(n):
    kb = types.InlineKeyboardMarkup()
    kb.add(types.InlineKeyboardButton(f"Натиснуто: {n}", callback_data="plus"))
    return kb
 
CITIES = ["Дніпро", "Київ", "Львів", "Одеса", "Харків"]
        
def cities_markup():
    markup = types.InlineKeyboardMarkup(row_width=2)
    buttons = [types.InlineKeyboardButton(c, callback_data=f"city_{c}") for c in CITIES]
    markup.add(*buttons)
    return markup

def gallery_kb(i):
    prev_i = (i - 1) % len(IMAGES)
    next_i = (i + 1) % len(IMAGES)
    kb = types.InlineKeyboardMarkup()
    kb.row(
        types.InlineKeyboardButton("Назад", callback_data=f"img_{prev_i}"),
        types.InlineKeyboardButton("Далі", callback_data=f"img_{next_i}")
    )
    return kb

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

def effects_kb(file_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("Ч/Б", callback_data=f"fx_gray_{file_id}"),
        InlineKeyboardButton("Миниатюра", callback_data=f"fx_thumb_{file_id}"),
        InlineKeyboardButton("Водяной знак", callback_data=f"fx_mark_{file_id}"),
        InlineKeyboardButton("Повернуть 90°", callback_data=f"fx_rot_{file_id}"),
    )
    return kb
