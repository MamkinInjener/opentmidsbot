import telebot
import json
from datetime import datetime
import random
import signal
from pathlib import Path
from strings import strings #to keep just code in this file and text in a seperate one. when i decided to have a separate file for strings i didnt really understanded why i would do this tbh 
import re

#thats where i basically store all my bots files on my phone :P
project_path = "/sdcard/.Python/bot/tmidsbot"

bot = telebot.TeleBot("8570892026:AAEWWmIjC8jPueI0QKQSUZnjUTA0bCO2Ajg")

if Path("data.json").is_file():
   with open(f"{project_path}/data.json", "r") as f:
      data = json.load(f)
   if type(data["chats"]) == list:
      print("datachats is found as list")
      chats_dict = {}
      for i in range(0, len(data["chats"])):
         chats_dict[data["chats"][i]] = {}
      data["chats"] = chats_dict
   print(data["chats"])
else:
   data = {
      "chats": {},
      "users": [],
      "usernames": {},
      "updatetime": 0
      }


def sendEveryChat(message):
   chat_ids = list(data["chats"].keys())
   for i in range(0, len(data["chats"])):
        chat_id = chat_ids[i]
        bot.send_message(chat_id, message)

def exitWarning(signum, frames):
   with open(Path(f"{project_path}/exitcode.txt"), "r") as code:
      code = int(code.read())
      sendEveryChat(strings.exited[code])
      if code==2:
         data["updatetime"] = str(datetime.now())
   with open(f"{project_path}/data.json", "w") as f:
      json.dump(data, f, indent=3)
      print(data)
   exit()

def getProfile(user_id):
   user = bot.get_chat(user_id)
   username = user.username
   first_name = user.first_name
   last_name = user.last_name
   bio = user.bio
   photos = bot.get_user_profile_photos(user_id, limit=1)
   pfp = None
   if photos.total_count > 0:
      pfp = bot.download_file(bot.get_file(photos.photos[0][-1].file_id).file_path)
   
   not_none = {}
   #cant really think of a more readable or better way than just check every single one...
   not_none["id"] = user_id
   if first_name is not None:
      not_none["first_name"] = first_name
   if last_name is not None:
      not_none["last_name"] = last_name
   if username is not None:
      not_none["username"] = username
   if bio is not None:
      not_none["bio"] = bio
   if pfp is not None:
      not_none["pfp"] = pfp
   return not_none

signal.signal(signal.SIGINT, exitWarning)


@bot.message_handler(commands=["start"])
def start(message):
    bot.reply_to(message, "Стартуем нахуй")


@bot.message_handler(commands=["credits"])
def tagAuthor(message):
    bot.reply_to(message, strings.credits)


@bot.message_handler(commands=["help"])
def help(message):
      bot.reply_to(message, strings.help)


@bot.message_handler(commands=["toggleThatOneGif"])
def settings(message):
   if message.from_user.id!=data["usernames"]["tmids2"]:
      return
   chat_id = message.chat.id
   if "thatonegif" not in data["chats"][chat_id]:
      data["chats"][chat_id]["thatonegif"] = True
   data["chats"][chat_id]["thatonegif"] = not data["chats"][chat_id]["thatonegif"]
   bot.reply_to(message, "Гифка была переключена!")


@bot.message_handler(func=lambda message: message.text.lower().splitlines()[0]=="пинг")
def ping(message):
   random_message = random.randint(0, len(strings.ping.responses)-1)
   response = strings.ping.responses[random_message]
   if response[0]!="/":
      bot.reply_to(message, response)
      return
   else:
      if response=="/yikes.gif" and data["chats"][message.chat.id]["thatonegif"] == False:
         #bruh i just hardcoded it
         response = strings.ping.responses[random_message+1]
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
         bot.reply_to(message, "Слушай, Тмидс, я тут наткнулся на неподдерживаемый файл, пофикси это, пж")


@bot.message_handler(func=lambda message: message.text.lower().split()[0]=="докс")
def dox(message):
   final_message = []
   if len(message.text.split())==1 or message.text.split()[1][0]!="@":
      if message.reply_to_message:
         profile = getProfile(message.reply_to_message.from_user.id)
      else:
         profile = getProfile(message.from_user.id)
   else:
      username = message.text.split()[1][1:]
      if username in data["usernames"]:
         profile = getProfile(data["usernames"][username])
      #bot.reply_to(message, "Функция докса по юзу еще не была сделана, но скоро все будет! Попробуйте использовать эту команду в ответ кому либо")
   if "bio" in profile:
      bio = profile["bio"]
      profile.pop("bio", None)
      friends = [bio.split()[i] for i in range(0, len(bio.split())) if bio.split()[i][0]=="@"]
      if len(friends)!=0:
         friends = f"{strings.dox["friends"]}" % ", ".join(friends)
   pfp = None
   if "pfp" in profile:
      pfp = profile["pfp"]
      profile.pop("pfp", None)
   profile_keys = list(profile.keys())
   for i in range(0, len(profile_keys)):
      final_message.append(strings.dox[profile_keys[i]] % profile[profile_keys[i]])
   if type(friends)!=list:
      final_message.append(friends)
   if pfp is not None:
      bot.send_photo(
         message.chat.id,
         pfp,
         caption=f"{"".join(final_message)}{strings.dox["pfp"]}",
         reply_to_message_id=message.message_id,
         show_caption_above_media=True
         )
   else:
      bot.reply_to(message, "".join(final_message))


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
         bot.send_animation(
            message.chat.id,
            gif,
            caption=final_message,
            reply_to_message_id=message.message_id
            )
   else:
      bot.reply_to(message, final_message)


@bot.message_handler(func=lambda message:message.text=="Гей" and message.from_user.id)
def debug(message):
   final_message = []
   if "updatetime" not in data:
      final_message.append(strings.debug["updatetime"] % "¯\\_(ツ)_/¯")
   else:
      final_message.append(strings.debug["updatetime"] % data["updatetime"])
   bot.reply_to(message, "\n".join(final_message))
   print(data)
   data.pop("hi", None)


@bot.message_handler(func=lambda message: True)
def storeChats(message):
   user_id = message.from_user.id
   chat_id = message.chat.id
   username = bot.get_chat(user_id).username
   if chat_id not in data["chats"]:
      data["chats"][chat_id] = {}
   if user_id not in data["users"]:
      data["users"].append(user_id)
   if username not in data["usernames"] and username is not None:
      data["usernames"][username] = user_id
   data["usernames"].pop(None, None)


@bot.message_handler(func=lambda message:message.reply_to_message and message.reply_to_message.from_user.id==bot.get_me().id)
def anwser(message):
   for phrase in range(0, len(strings.response.interactions)):
      words_set = set(message.text.lower().split())
      if len(words_set)!=len(strings.response.interactions[phrase]["trigger_words"]):
         continue
      for word in range(0, len(strings.response.interactions[phrase]["trigger_words"])):
         words_set = words_set-strings.response.interactions[phrase]["trigger_words"][word]
      print(words_set, phrase, word)
      if not words_set:
         anwser_keys_array = strings.response.interactions[phrase]["anwsers"]
         break
      else:
         return #so that the "anwser_keys_array not declared" errors wouldnt trash my log
                #it worked fine before i added the early return, but now it would be cleaner for me, as the developer
   #made a lot of variables to keep code cleaner, or else i would have to write strings.response.anwsers 10 times if not more
   anwser_key = anwser_keys_array[random.randint(0, len(anwser_keys_array)-1)]
   anwser_array = strings.response.anwsers[anwser_key]
   anwser = anwser_array[random.randint(0, len(anwser_array)-1)]
   bot.reply_to(message, anwser)


if __name__=="__main__":
    print("Бот запущен!")
    sendEveryChat("Бот запущен!")
    bot.infinity_polling()