import telebot
import sqlite3
from datetime import datetime
import random
import sys
import importlib
import logging
import signal
import threading
import queue
from pathlib import Path
from strings import strings #to keep just code in this file and text in a seperate one. when i decided to have a separate file for strings i didnt really understanded why i would do this tbh 

project_path = Path(__file__).resolve().parent

tmids_id = 6360005017

with open("api.txt", "r") as file:
   text = file.read().splitlines()
   bot = telebot.TeleBot(text[0])

logger = logging.getLogger(__name__)
console_stream = logging.StreamHandler(sys.stdout)
logging.basicConfig(filename='bot.log', level=logging.DEBUG)
console_stream.setLevel(logging.INFO)
logger.addHandler(console_stream)

db = sqlite3.connect(f"{project_path}/data.db", check_same_thread=False) #lets just how that check_same_thread flag wont break anything
cursor = db.cursor()

cursor.executescript("""
CREATE TABLE IF NOT EXISTS chats (
chat_id INTEGER PRIMARY KEY,
user_list TEXT,
that_one_gif BOOLEAN DEFAULT FALSE,
global_messages BOOLEAN DEFAULT TRUE
);
CREATE TABLE IF NOT EXISTS users (
user_id INTEGER PRIMARY KEY,
username TEXT
)""")
#user_list in chats is unused for now

class columns:
   boolean = ["global_messages"]
   integer = []
   all = boolean + integer

q = queue.Queue(maxsize=0)
lock = threading.Lock()

for i in range(0, len(columns.all)):
   try:
      cursor.execute(f"ALTER TABLE chats ADD COLUMN {columns.all[i]}")
   except sqlite3.OperationalError:
      pass

db.commit()

##############################

def sendEveryChat(message):
   logger.info(f"Ran sendEveryChat function. Sending {message}")
   lock.acquire()
   cursor.execute("SELECT chat_id, global_messages FROM chats WHERE global_messages = TRUE")
   chat_ids = [row[0] for row in cursor.fetchall()]
   lock.release()
   for i in range(0, len(chat_ids)):
      logging.debug(f"Iterarion: {i}, Chat ID: {chat_ids[i]}")
      bot.send_message(chat_ids[i], message)


def exitWarning(signum, frames):
   logging.info("Exiting program")
   if not Path(f"{project_path}/exitcode.txt").is_file():
      logging.info("Didn't find exitcode.txt, creating new")
      f = open(f"{project_path}/exitcode.txt", "w")
      f.close()
   with open(Path(f"{project_path}/exitcode.txt"), "r") as code:
      code = code.read()
      try:
         code = int(code)
      except ValueError:
         code = 0
      logging.debug(f"Exit code: {code}")
      sendEveryChat(strings.info.exited[code])
   logging.info("Sending exit task to write thread")
   q.put(False)
   db.commit()
   db.close()
   logging.info("Exiting")
   exit()
 
def getProfile(user_id):
   logger.info("Ran getProfile function")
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
   #cant really think of a better way than just check every single one...
   not_none["id"] = user_id
   if first_name is not None: not_none["first_name"] = first_name
   else: logger.debug("First name is none")
   
   if last_name is not None: not_none["last_name"] = last_name
   else: logger.debug("Last name is none")
   
   if username is not None: not_none["username"] = username
   else: logger.debug("Username is none")
   
   if bio is not None: not_none["bio"] = bio
   else: logger.debug("Bio is none")
   
   if pfp is not None: not_none["pfp"] = pfp
   else: logger.debug("Profile picture is none")
   
   return not_none

#thread for writing to the sqlite database
def secondThread():
   while True:
      if q.empty(): continue
      logger.debug("Got a task")
      i = q.get()
      if not i:
         logger.info("Got an exit rask")
         break #when the bot is supposed to end i will send False to the queue
      logger.debug("Waiting for lock")
      lock.acquire()
      if len(i)>1:
         cursor.execute(i[0], i[1])
      else:
         cursor.execute(i[0])
      logger.debug("Task done")
      q.task_done()
      db.commit()
      lock.release()
      logger.debug("Released lock")


writeThread = threading.Thread(target=secondThread)
 
signal.signal(signal.SIGINT, exitWarning)

##############################

@bot.message_handler(commands=["start"])
def start(message):
   bot.reply_to(message, "Стартуем нахуй")


@bot.message_handler(commands=["credits"])
def tagAuthor(message):
   bot.reply_to(message, strings.info.credits, parse_mode="MarkdownV2")


@bot.message_handler(commands=["help"])
def help(message):
   bot.reply_to(message, strings.info.help, parse_mode="MarkdownV2")


@bot.message_handler(commands=["muteme"])
def muteme(message):
   logger.info("Ran muteme command")
   chat_id = message.chat.id
   message_id = message.message_id
   with open(f"{project_path}/media/muteme.webp", "rb") as sticker:
      logger.debug("Loaded sticker")
      bot.send_sticker(chat_id, sticker, reply_to_message_id=message_id)
      logger.debug("Came")

@bot.message_handler(commands=["updatemedia"])
def load(message):
   logging.info("Ran load media function")
   if message.from_user.id!=tmids_id:
      return
   importlib.reload(strings)
   #TODO: load /media. Implement after automatic media load


@bot.message_handler(commands=["settings"])
def settings(message):
   logger.info("Ran settings function")
   chat_id = message.chat.id
   user_id = message.from_user.id
   args = message.text.lower().split(" ")
   role = bot.get_chat_member(chat_id, user_id).status
   if len(args)==1:
      bot.reply_to(message, strings.info.settings, parse_mode="MarkdownV2")
      logger.info("Replied with settings info")
   match role:
      case "administrator" | "creator":
         logger.info("High role detected. Access to settings granted")
      case _:
          if user_id!=tmids_id:
             return
   logger.info("Access to settings granted")
   if args[1].lower() not in set(columns.all):
      bot.reply_to(message, "Неизвестная настройка!")
      return
   match args[2].lower():
      case "?":
         lock.acquire()
         cursor.execute(f"SELECT {args[1]} FROM chats WHERE chat_id = ?", (chat_id,))
         value = cursor.fetchone()[0]
         bot.reply_to(message, f"Значение настройки {args[1]} сейчас {value}")
         lock.release()
      case "false" | "0":
         q.put([f"UPDATE chats SET {args[1]} = FALSE WHERE chat_id = ?", (chat_id,)])
         bot.reply_to(message, "Настройка была отключена")
      case "true" | "1":
         q.put([f"UPDATE chats SET {args[1]} = TRUE WHERE chat_id = ?", (chat_id,)])
         bot.reply_to(message, "Настройка была включена")
      case _:
         q.put([f"UPDATE chats SET {args[1]} = not {args[1]} WHERE chat_id = ?", (chat_id,)])
         bot.reply_to(message, "Настройка была переключена")
   logger.info("Setting updated")
       

@bot.message_handler(func=lambda message: message.reply_to_message and message.reply_to_message.from_user.id==bot.get_me().id)
def anwser(message):
   logger.info("Checking message for insults")
   for phrase in range(0, len(strings.response.interactions)):
      words_set = set(message.text.lower().split())
      if len(words_set)!=len(strings.response.interactions[phrase]["trigger_words"]):
         continue
      for word in range(0, len(strings.response.interactions[phrase]["trigger_words"])):
         words_set = words_set-strings.response.interactions[phrase]["trigger_words"][word]
      if not words_set:
         anwser_keys_array = strings.response.interactions[phrase]["anwsers"]
         break
      else:
         return #so that the "anwser_keys_array not declared" errors wouldnt trash my log
                #it worked fine before i added the early return, but now it would be cleaner for me, as the developer
   #made a lot of variables to keep code cleaner, or else i would have to write strings.response.anwsers 10 times if not more
   logger.debug("Starting anti-troll protocol!")
   anwser_key = anwser_keys_array[random.randint(0, len(anwser_keys_array)-1)]
   anwser_array = strings.response.anwsers[anwser_key]
   anwser = anwser_array[random.randint(0, len(anwser_array)-1)]
   logger.debug(f"""
   User ID: {message.from_user.id},
   Message: {message.text},
   Response: {anwser}
      """)
   bot.reply_to(message, anwser)


@bot.message_handler(func=lambda message: message.text.lower().splitlines()[0]=="пинг")
def ping(message):
   logger.info("Ran ping function")
   chat_id = message.chat.id
   random_message = random.randint(0, len(strings.ping.responses)-1)
   response = strings.ping.responses[random_message]
   if response[0]!="/":
      bot.reply_to(message, response)
      return
   response = Path(f"{project_path}/media/ping/{response}")
   if not response.is_file():
      logger.warning(f"Non working filepath! {response}")
      return
   with open(response, "rb") as media:
      match response.suffix:
         case ".gif":
            bot.send_animation(chat_id, media, reply_to_message_id=message.message_id)
         case ".mp4" | ".mov":
           bot.send_video(chat_id, media, reply_to_message_id=message.message_id)
         case ".jpeg" | ".jpg" | ".png":
           bot.send_photo(chat_id, media, reply_to_message_id=message.message_id)
         case ".webp" | ".webm":
            bot.send_sticker(chat_id, media, reply_to_message_id=message.message_id)
         case _:
            logger.warning(f"Unsupported media format! {response}")


@bot.message_handler(func=lambda message: message.text.lower().split()[0]=="докс")
def dox(message):
   logger.info("Ran dox function")
   final_message = []
   if len(message.text.split())==1 or message.text.split()[1][0]!="@":
      if message.reply_to_message:
         profile = getProfile(message.reply_to_message.from_user.id)
      else:
         profile = getProfile(message.from_user.id)
   else:
      username = message.text.split()[1][1:]
      lock.acquire()
      cursor.execute("SELECT username FROM users")
      usernames = [row[0] for row in cursor.fetchall()]
      lock.release()
      if username in usernames:
         lock.acquire()
         cursor.execute("SELECT user_id FROM users WHERE username = ?", (username,))
         target_id = cursor.fetchone()[0]
         profile = getProfile(target_id)
         lock.release()
      else:
         bot.reply_to(message, "Участник не найден!")
         return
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
   if pfp is None:
      bot.send_photo(
         message.chat.id,
         pfp,
         caption=f"{"".join(final_message)}{strings.dox["pfp"]}",
         reply_to_message_id=message.message_id,
         show_caption_above_media=True
         )
   else:
      bot.reply_to(message, "".join(final_message))
   logging.debug("".join(final_message))

@bot.message_handler(func=lambda message: message.text.lower().split()[0]=="всех")
def roleplayAll(message):
   logging.info("Ran chat roleplay function")
   username = message.from_user.first_name
   user_id = message.from_user.id
   if username is None:
      username = "Участник"
   args = message.text.lower().split()
   if len(args)<2:
      bot.reply_to(message, strings.info.roleplay)
      logging.info("Replied with roleplay info")
      return
   actions = list(strings.roleplay.actions["commands"].keys())
   for i in range(0, len(actions)):
      if args[1] in strings.roleplay.actions["commands"][actions[i]]:
         act = actions[i]
         break
   responses = strings.roleplay.actions["responses"][act]
   final_message = f"[{username}](tg://user?id={user_id}) {responses[random.randint(0, len(responses)-1)]}"
   path_to_gif = f"{project_path}/media/roleplay/action_{act}.mp4"
   logging.debug(f"User ID: {user_id}\nUsername: {username}\nTarget: {message.chat.id}")
   if Path(path_to_gif).is_file():
      with open(path_to_gif, "rb") as gif:
         bot.send_animation(
            message.chat.id,
            gif,
            caption=final_message,
            reply_to_message_id=message.message_id,
            parse_mode="MarkdownV2"
            )
   else:
      bot.reply_to(message, final_message)


@bot.message_handler(func=lambda message: True)
def storeChats(message):
#   if message.from_user.id==6963949672: #айди аккаунта рикардо
#      with open(Path(f"{project_path}/media/quit.webp"), "rb") as sticker:
#         bot.send_sticker(message.chat.id, sticker)
#      bot.leave_chat(message.chat.id)   
   user_id = message.from_user.id
   chat_id = message.chat.id
   username = message.from_user.username
   q.put(["INSERT OR REPLACE INTO chats (chat_id) VALUES(?)", (chat_id,)])
   q.put(["INSERT OR REPLACE INTO users (user_id , username) VALUES(?, ?)", (user_id, username)])
   logger.info("Saved user data")
   logger.debug(f"Chat ID: {chat_id}\nUser ID: {user_id}\nUsername: {profile.username}")
   lock.release()


if __name__=="__main__":
    logger.info("Bot running!")
    sendEveryChat("Бот запущен!")
    writeThread.start()
    bot.infinity_polling()