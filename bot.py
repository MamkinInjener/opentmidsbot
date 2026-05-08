import telebot
import json
import random
import signal
from pathlib import Path
from strings import strings #for all the text that i would edit often enough 
import re

#thats where i basically store all my bots files :P
project_path = "/sdcard/.Python/bot/tmidsbot"

bot = telebot.TeleBot("8570892026:AAEWWmIjC8jPueI0QKQSUZnjUTA0bCO2Ajg")


if Path("data.json").is_file():
   with open(f"{project_path}/data.json", "r") as f:
         data = json.load(f)
else:
      data = {}
      data["chats"] = []

def sendEveryChat(message):
   for i in range(0, len(data["chats"])):
        chat_id = chat_ids[i]
        bot.send_message(chat_id, message)
        exit()

def updateWarning(signum, frame):
   sendEveryChat("У бота появилось обновление! Бот временно отключается, ожидайте включения")

def shortcutKillWarning(signum, frame):
   sendEveryChat("Автор бота в срочно отключил его вручную в терминале! Ожидайте включения")

signal.signal(signal.SIGUSR1, updateWarning)
signal.signal(signal.SIGINT, shortcutKillWarning)

@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(message, "Стартуем нахуй")

@bot.message_handler(commands=["credits"])
def tagAuthor(message):
    bot.reply_to(message, strings.credits)

@bot.message_handler(commands=["help"])
def help(message):
    bot.reply_to(message, strings.help)
@bot.message_handler(func=lambda message: message.text.lower().splitlines()[0]=="пинг")
def ping(message):
   random_message = random.randint(0, len(strings.ping.responses)-1)
   response = strings.ping.responses[random_message]
   if response[0]!="/":
      bot.reply_to(message, response)
      return
   else:
      response = Path(f"{project_path}/media/ping{response}")
   if not response.is_file():
      return
   with open(response, "rb") as media:
      if response.suffix==".gif":
            bot.send_animation(message.chat.id, media, reply_to_message_id=message.message_id)
      elif response.suffix==".mp4" or response.suffix==".mov":
         bot.send_video(message.chat.id, media, reply_to_message_id=message.message_id)
      elif response.suffix==".jpeg" or response.suffix==".jpg" or response.suffix==".png":
         bot.send_photo(message.chat.id, media, reply_to_message_id=message.message_id)
      else:
         bot.reply_to(message, "Слушай, тмидс, я тут наткнулся на неподдерживаемый файл, пофикси это, пж")

@bot.message_handler(func=lambda message: message.text.lower().split()[0]=="всех")
def roleplayAll(message):
   username = bot.get_chat(message.from_user.id).username
   if username is not None:
      username = f"@{username}"
   elif message.from_user.first_name is not None:
      username=message.from_user.first_name
   else:
      username = "Участник"
   args = message.text.lower().split()
   if len(args)<2:
         bot.reply_to(message, "Используйте эту команду чтобы использовать рп действие на весь чат сразу!\nДля этого вторым словом напишите ваше действие, например 'поцеловать' или 'обнять'")
         return
   actions = list(strings.roleplay.actions["commands"].keys())
   for i in range(0, len(actions)):
      if args[1] in strings.roleplay.actions["commands"][actions[i]]:
         act = actions[i]
         break
   responses = strings.roleplay.actions["responses"][act]
   final_message = f"{username} {responses[random.randint(0, len(responses)-1)]}"
   path_to_gif = f"{project_path}/media/roleplay/action_{act}.mp4"
   if Path(path_to_gif).is_file():
      with open(path_to_gif, "rb") as gif:
         bot.send_animation(message.chat.id, gif, caption=final_message, reply_to_message_id=message.message_id)
   else:
      bot.reply_to(message, final_message)

@bot.message_handler(func=lambda message:message==True)
def storeChats(message):
   if message.chat.id not in data["chats"]:
      data["chats"].append(message.chat.id)

@bot.message_handler(func=lambda message:message.reply_to_message and message.reply_to_message.from_user.id==bot.get_me().id)
def anwser(message):
   for phrase in range(0, len(strings.profanity.swears)):
      words_set = set(message.text.lower().split())
      if len(words_set)!=len(strings.profanity.swears[phrase]["trigger_words"]):
         continue
      for word in range(0, len(strings.profanity.swears[phrase]["trigger_words"])):
         words_set = words_set-strings.profanity.swears[phrase]["trigger_words"][word]
      print(words_set, phrase, word)
      if not words_set:
         anwser_keys_array = strings.profanity.swears[phrase]["anwsers"]
         break
   #made a lot of variables to keep code cleaner, or else i would have to write strings.profanity.anwsers 10 times if not more
   anwser_key = anwser_keys_array[random.randint(0, len(anwser_keys_array)-1)]
   anwser_array = strings.profanity.anwsers[anwser_key]
   anwser = anwser_array[random.randint(0, len(anwser_array)-1)]
   bot.reply_to(message, anwser)

if __name__=="__main__":
    print("Бот запущен!")
    chat_ids = data["chats"]
    for i in range(0, len(data["chats"])):
        chat_id = chat_ids[i]
        bot.send_message(chat_id, "Бот запущен!")
    bot.infinity_polling()
    with open(f"{project_path}/data.json", "w") as f:
        json.dump(data, f, indent=3)