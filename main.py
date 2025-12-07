import telebot
from telebot import types
import json
import threading
import time

TOKEN = "7817448534:AAGXnzCC0HL8gbkEuKZYMO51uf8zh4LhkaY"

bot = telebot.TeleBot(TOKEN)
user_data = {}


def read_file(name):
    try:
        with open(f"{name}.json", 'r', encoding='utf-8') as file:
            data = json.load(file)
    except FileNotFoundError:
        data = {"workouts_info": [], "journal": ""}
    return data


def save_info(data):
    with open("info.json", 'w', encoding='utf-8') as file:
        json.dump(data, file, ensure_ascii=False, indent=2)


@bot.message_handler(commands=['start'])
def handle_start(message):
    data = read_file("workouts")
    bot.send_message(message.chat.id, "Добро пожаловать! Выбери тренировки и время в которое хочешь заниматься:")
    for workout in data['workouts']:
        final_message = f"{workout['name']}\n\n{workout['description']}\n"
        for exercise in workout["exercises"]:
            final_message += f'💪 {exercise}\n'
        bot.send_message(message.chat.id, final_message)


@bot.message_handler(commands=['add_workout'])
def handle_add(message):
    keyboard = types.InlineKeyboardMarkup()
    keyboard.add(types.InlineKeyboardButton("Кардиотренировка", callback_data="w/o:Кардиотренировка"))
    keyboard.add(types.InlineKeyboardButton("Силовая тренировка", callback_data="w/o:Силовая тренировка"))
    keyboard.add(types.InlineKeyboardButton("Гибкость", callback_data="w/o:Гибкость"))
    keyboard.add(types.InlineKeyboardButton("Функциональная", callback_data="w/o:Функциональная"))
    bot.send_message(message.chat.id, "Выбери тип тренировки:", reply_markup=keyboard)


@bot.callback_query_handler(func=lambda call: call.data.startswith("w/o:"))
def handle_workout_choice(call):
    workout = call.data.replace("w/o:", "")
    chat_id = call.message.chat.id
    user_data[chat_id] = {"workout": workout}

    bot.edit_message_text(chat_id=chat_id, message_id=call.message.message_id,
                          text=f"Вы выбрали тренировку: {workout}\nТеперь введите время (например, 18:30):",
                          reply_markup=None)
    bot.register_next_step_handler(call.message, handle_time_input)


def handle_time_input(message):
    time_input = message.text
    workout = user_data.get(message.chat.id, {}).get("workout")

    if time_input[-2] == "0":
        time_input = time_input[:-2] + time_input[-1]

    if workout:
        data = read_file("info")
        data["workouts_info"].append({
            "id": str(message.chat.id),
            "workout": workout,
            "time": time_input
        })
        save_info(data)
        bot.send_message(message.chat.id, f"✅ Тренировка '{workout}' в {time_input} сохранена")


@bot.message_handler(commands=['delete_workout'])
def handle_delete(message):
    bot.send_message(message.chat.id, "Введите точное название тренировки, которую хотите удалить:")
    bot.register_next_step_handler(message, delete_by_name)


def delete_by_name(message):
    data = read_file("info")
    user_id = str(message.chat.id)
    workout_name = message.text

    for w_o in data["workouts_info"]:
        if w_o["workout"] == workout_name and w_o["id"] == user_id:
            data["workouts_info"].remove(w_o)
            save_info(data)
            break
    bot.send_message(message.chat.id, "Тренировка удалена")


@bot.message_handler(commands=['read_journal'])
def handle_read(message):
    data = read_file("info")
    try:
        bot.send_message(message.chat.id, data["journal"][str(message.chat.id)])
    except:
        bot.send_message(message.chat.id, "У вас еще нет записей в журнале")


@bot.message_handler(commands=['write_journal'])
def handle_write(message):
    bot.send_message(message.chat.id, "Опиши, как прошла тренировка:")
    bot.register_next_step_handler(message, save_journal)


def save_journal(message):
    data = read_file("info")
    data["journal"][str(message.chat.id)] = message.text
    save_info(data)
    bot.send_message(message.chat.id, "📝 Журнал обновлён.")


def notify_users():
    while True:
        data = read_file("info")
        now = time.localtime(time.time())
        now_h = now.tm_hour
        now_m = now.tm_min

        for i in data.get("workouts_info", []):
            print(i.get("time"), f"{now_h}:{now_m}")
            if i.get("time") == f"{now_h}:{now_m}":
                bot.send_message(int(i["id"]), f"У вас начинается тренировка: {i['workout']}!!!")

        time.sleep(30)


potok = threading.Thread(target=notify_users, daemon=True)
potok.start()


bot.polling(none_stop=True)
