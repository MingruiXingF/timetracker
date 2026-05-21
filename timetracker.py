from win32gui import GetForegroundWindow
import psutil
import time
import win32process
import win32gui
import win32ui
# from customtkinter import *
import tkinter
from tkinter import ttk
from tkinter import font
import sv_ttk
import pprint as pprint
import json
from collections import Counter
from PIL import Image, ImageTk
import os
import threading
import whisper
import sounddevice as sd
#import numpy as np
from pynput import keyboard
from pynput.keyboard import Key, Listener
import gtts
import re
import pygame
from word2number import w2n

# pip install psutil pywin32 sv-ttk Pillow openai-whisper sounddevice pynput gTTS pygame word2number
# if need to install stuff

def vk_held(vk_code):
    return any(hasattr(k, 'vk') and k.vk == vk_code for k in current_keys)

def on_press(key): # keep track of keys being held
    current_keys.add(key)
    print(key)
    if hasattr(key, 'vk'):
        print(f"key code: {key.vk}")
    
    try:
        ctrl = keyboard.Key.ctrl_l in current_keys or keyboard.Key.ctrl_r in current_keys
        alt = keyboard.Key.alt_l in current_keys or keyboard.Key.alt_r in current_keys
        
        if ctrl and alt and vk_held(82): #82 should mean r, at least in the qwerty keyboard idk about other keyboards like azerty
            threading.Thread(target=listen_whisper, daemon=True).start()
            print("Whisper started!")

    except Exception as e:
        print(f"{e}") 
        miku.after(1000, startthefckinglistener)
        return False


def on_release(key): #discard key from the memory when releasing it as to avoid lag
    print('{0} release'.format(key))
    current_keys.discard(key)

def split_words(text): #split text
    return re.findall(r'[a-zA-Z0-9]+', text)

def split_wordswithperiod(text): #split text and keep period (for decimals)
    return re.findall(r'[a-zA-Z0-9\.]+', text)

def startthefckinglistener(): #keyboard listner
    global furina
    print("listner started")
    furina = Listener(on_press=on_press, on_release=on_release)
    furina.start()

'''def stopthefckinglistener(): #this function used to do smth but now just stays dormant. We could activate this and the focus in and focus out code at the end for some performance improvements but
    global furina # from what I see the current model is already efficient enough to run whatever in the background as long as you were originally able to run it before using this.
    if furina and furina.is_alive(): # this function combined with the focus in and focus out code just makes it so that the keyboard listener is only on if the window is being focused on.
        furina.stop()
        print("listener stopped")'''

def record_audio(seconds, samplerate): # audio recording
    print("Recording...")
    audio = sd.rec(int(seconds * samplerate), samplerate=samplerate, channels=1, dtype='float32')
    sd.wait()
    return audio.flatten()

def listen_whisper(): #to start the recording
    tts = gtts.gTTS("Starting Voice Listner.", lang='en', tld="com")
    tts.save(AUDIO_CACHE+"/startinglistner.mp3")
    pygame.mixer.music.load(AUDIO_CACHE+"/startinglistner.mp3")
    pygame.mixer.music.play()
    while pygame.mixer.music.get_busy():
        time.sleep(0.1)
    pygame.mixer.music.unload()
    print("Starting whisper listener...")
    audio = record_audio(5, 16000)
    print(f"Audio recorded, shape: {audio.shape}, max volume: {audio.max():.4f}")
    print("Transcribing...")
    result = model.transcribe(audio, fp16=False)
    words_spoken = split_words(result['text']) #parse voice command into individual words (that also removes all numbers and symbols)
    print(words_spoken)
    processvoicecommand(words_spoken)

def processvoicecommand(words): # process voice command after sparsing it
    print("Processing voice command")
    
    play = any(equals_ignore_case(w, "play") for w in words)
    total = any(equals_ignore_case(w, "total") for w in words)
    time = any(equals_ignore_case(w, "time") for w in words)
    toggle = any(equals_ignore_case(w, "toggle") for w in words)
    text = any(equals_ignore_case(w, "text") for w in words)
    font = any(equals_ignore_case(w, "font") for w in words)
    pause = any(equals_ignore_case(w, "pause") for w in words)
    stop = any(equals_ignore_case(w, "stop") for w in words)
    speech = any(equals_ignore_case(w, "speech") for w in words)
    top = any(equals_ignore_case(w, "top") for w in words)
    session = any(equals_ignore_case(w, "session") for w in words)
    all_ = any(equals_ignore_case(w, "all") for w in words)
    reminder = any(equals_ignore_case(w, "reminder") for w in words)
    set_ = any(equals_ignore_case(w, "set") for w in words)
    shutdown = any(equals_ignore_case(w, "shutdown") for w in words)
    power = any(equals_ignore_case(w, "power") for w in words)
    help_ = any(equals_ignore_case(w, "help") for w in words)
    commands = any(equals_ignore_case(w, "commands") for w in words)

    if play and total and time:
        tts = gtts.gTTS("Getting total for every app.", lang="en", tld="com")
        tts.save(AUDIO_CACHE+"/totaleverything.mp3")
        play_audio(AUDIO_CACHE+"/totaleverything.mp3", on_finish=totaleverything_tts)
    elif top and session and time:
        tts = gtts.gTTS("Getting most used app this session.", lang="en", tld="com")
        tts.save(AUDIO_CACHE+"/mosttimesession.mp3")
        play_audio(AUDIO_CACHE+"/mosttimesession.mp3", on_finish=mosttimesession_tts)
    elif top and all_ and time:
        tts = gtts.gTTS("Getting most used app of all time.", lang="en", tld="com")
        tts.save(AUDIO_CACHE+"/mosttimealltime.mp3")
        play_audio(AUDIO_CACHE+"/mosttimealltime.mp3", on_finish=mosttimealltime_tts)
    elif (pause or stop) and speech:
        pausespeech()
    elif toggle and (text or font):
        tts = gtts.gTTS("Toggling font", lang="en", tld="com")
        tts.save(AUDIO_CACHE+"/togglefont.mp3")
        play_audio(AUDIO_CACHE+"/togglefont.mp3", on_finish=toggle_font)
    elif reminder and set_:
        tts = gtts.gTTS("Setting reminder.", lang="en", tld="com")
        tts.save(AUDIO_CACHE+"/setreminder.mp3")
        play_audio(AUDIO_CACHE+"/setreminder.mp3", on_finish=settimer)
    elif (shutdown or power) and set_:
        tts = gtts.gTTS("Setting shutdown timer.", lang="en", tld="com")
        tts.save(AUDIO_CACHE + "/setshutdowntimer.mp3")
        play_audio(AUDIO_CACHE + "/setshutdowntimer.mp3", on_finish=setshutdowntimer)
    elif help_ and commands:
        tts = gtts.gTTS("Showing voice commands.", lang="en", tld="com")
        tts.save(AUDIO_CACHE+"/showcommands.mp3")
        play_audio(AUDIO_CACHE+"/showcommands.mp3", on_finish=speak_commands)
    else:
        tts = gtts.gTTS("Failed to recognise command", lang="en", tld="com")
        tts.save(AUDIO_CACHE+"/failedtorecognisecommand.mp3")
        play_audio(AUDIO_CACHE+"/failedtorecognisecommand.mp3")

def pausespeech(): # stop whatever the thing is yapping on about
    pygame.mixer.music.stop()

def equals_ignore_case(a, b): #check if the word is identical
    return a.lower() == b.lower()

def get_exe_path(app_name): #get the path of the exe if possible, without the .exe suffix. Used to get the icon
    if app_name in exe_cache:
        return exe_cache[app_name]
    try:
        for proc in psutil.process_iter(['name', 'exe']):
            if proc.info['name'] and proc.info['name'].replace(".exe", "") == app_name:
                path = proc.info['exe']
                if path:
                    exe_cache[app_name] = path
                    return path
    except Exception:
        pass
    return None

def get_app_icon(app_name, size=20): # get the icon and cache it
    if app_name in icon_cache:
        return icon_cache[app_name]
    
    icon_path = os.path.join(ICON_DIR, f"{app_name}.png")

    if os.path.exists(icon_path):
        try:
            img = Image.open(icon_path).resize((size, size), Image.LANCZOS)
            photo = ImageTk.PhotoImage(img)
            icon_cache[app_name] = photo
            return photo
        except Exception as e:
            print(f"Didnt find the applmao {app_name}")

    exe_path = get_exe_path(app_name)
    if not exe_path:
        return None
    
    try:
        large, small = win32gui.ExtractIconEx(exe_path, 0)
        icon_handle = large[0] if large else (small[0] if small else None)
        if not icon_handle:
            return None

        hdc = win32ui.CreateDCFromHandle(win32gui.GetDC(0))
        hbmp = win32ui.CreateBitmap()
        hbmp.CreateCompatibleBitmap(hdc, 32, 32)
        hdc_mem = hdc.CreateCompatibleDC()
        hdc_mem.SelectObject(hbmp)
        hdc_mem.DrawIcon((0, 0), icon_handle)

        bmp_info = hbmp.GetInfo()
        bmp_bits = hbmp.GetBitmapBits(True)
        img = Image.frombuffer(
            "RGBA",
            (bmp_info["bmWidth"], bmp_info["bmHeight"]),
            bmp_bits, "raw", "BGRA", 0, 1
        )
        img = img.resize((size, size), Image.LANCZOS)
        img.save(icon_path, "PNG")
        win32gui.DestroyIcon(icon_handle)
        if small:
            for s in small:
                try: win32gui.DestroyIcon(s)
                except: pass
        hdc_mem.DeleteDC()
        win32gui.ReleaseDC(0, win32gui.GetDC(0))

        photo = ImageTk.PhotoImage(img)
        icon_cache[app_name] = photo
        return photo

    except Exception as e:
        print(f"Icon error for {app_name}: {e}")
        return None

def toggle_font(): #set the size of the text
    global largefont, new_font
    
    size = 20 if not largefont else 10
    largefont = not largefont
    
    style = ttk.Style()
    

    style.configure("Treeview", font=(None, size), rowheight=size*2) 
    

    style.configure("Treeview.Heading", font=(None, size, "bold"))
    
    new_font = (None, size)
    size_btn.config(font=new_font)
    size_btn.config(text="Small Text" if largefont else "Big Text")
    speechbtn.config(font=new_font)
    
    if size==20:
        wrapsize=200
        miku.geometry("1000x700")
    else:
        wrapsize=100
        miku.geometry("800x700")

    helpbtn.config(wraplength=wrapsize, font=new_font)
    shutdownbtn.config(wraplength=wrapsize, font=new_font)
    reminderbtn.config(wraplength=wrapsize, font=new_font)

def reminderpopup(): #for the reminder popup (to show a reminder when the time is up)
    popup = tkinter.Toplevel(miku)
    popup.title("Enter Info")
    popup.geometry("500x500")
    tkinter.Label(popup, text="Enter time until reminder: ", fg="white", font=new_font).pack(pady=5)
    
    tkinter.Label(popup, text="Hours: ", font=new_font).pack(pady=5)
    hours = tkinter.Entry(popup)
    hours.pack(pady=5)
    tkinter.Label(popup, text="Minutes: ", font=new_font).pack(pady=5)
    mins = tkinter.Entry(popup)
    mins.pack(pady=5)
    
    def confirm():
        try:
            hours_value = float(hours.get()) if hours.get().strip() else 0
            mins_value = float(mins.get()) if mins.get().strip() else 0
            seconds = int(hours_value * 3600 + mins_value * 60)
            threading.Thread(target=reminder_thread, args=(seconds,), daemon=True).start()
            popup.destroy()
        except ValueError:
            invalidinput()
    
    tkinter.Button(popup, text="OK", command=confirm).pack(pady=5)

def shutdownpopup(): # to set a timer to shutdown, do keep in mind that this will erase all work that isnt saved and will kick you out of whatever game you are in
    popup = tkinter.Toplevel(miku)
    popup.title("Enter Info")
    popup.geometry("500x500")
    tkinter.Label(popup, text="Enter time until shutdown: ", fg="white", font=new_font).pack(pady=5)
    
    tkinter.Label(popup, text="Hours: ", font=new_font).pack(pady=5)
    hours = tkinter.Entry(popup)
    hours.pack(pady=5)
    tkinter.Label(popup, text="Minutes: ", font=new_font).pack(pady=5)
    mins = tkinter.Entry(popup)
    mins.pack(pady=5)
    
    def confirm():
        try:
            hours_value = float(hours.get()) if hours.get().strip() else 0
            mins_value = float(mins.get()) if mins.get().strip() else 0
            seconds = hours_value * 3600 + mins_value * 60
            starlit=tkinter.Toplevel(miku)
            starlit = tkinter.Toplevel(miku)
            starlit.title("Are you sure?")
            starlit.geometry("600x300")
            starlit.attributes("-topmost", True)
            tkinter.Label(starlit, text="This WILL shutdown the computer\nand erase all work you do not have saved\nyou can stop the shutdown by closing the app.", fg="white", font=new_font).pack(pady=5)
            tkinter.Button(starlit, text="Yes", command=lambda:shutdowncomputer(seconds)).pack(pady=5)
        except ValueError:
            invalidinput()
    tkinter.Button(popup, text="OK", command=confirm).pack(pady=5)

def invalidinput(): #popup if there is invalid entries
    job=tkinter.Toplevel(miku)
    job.title("invalid numbers")
    job.attributes("-topmost", True)
    job.geometry("300x300")
    tkinter.Label(job, text="Invalid Input! ", fg="white", font=new_font).pack(pady=5)

def reminder_thread(seconds): #timer to set for reminder
    time.sleep(seconds)
    realpopupforreminder()

def realpopupforreminder(): #actual popup for the reminder
    popup = tkinter.Toplevel(miku)
    popup.title("Time is UP!")
    popup.geometry("500x500")
    popup.attributes("-topmost", True)
    tkinter.Label(popup, text="Timer you set is done!", fg="white", font=new_font).pack(pady=5)

def get_app(): #get the app name and stuff
    try:
        hwnd = GetForegroundWindow()
        window_title = win32gui.GetWindowText(hwnd)
        pid = win32process.GetWindowThreadProcessId(hwnd)[1]
        proc = psutil.Process(pid)
        process_name = proc.name().replace(".exe", "")
        
        generic_names = ["EasyAntiCheat", "steam", "epicgameslauncher", "GameBar", "Game", "Win64"]
        if any(g.lower() in process_name.lower() for g in generic_names) or "shipping" in process_name.lower(): #for games but some games use some sort of launcher and we dont know what the actual name is so this just tries to get the windows name
            exe_path = proc.exe()  
            app_name = window_title if window_title else process_name
            exe_cache[app_name] = exe_path  # manually cache it under the window title name
            return app_name
        
        return process_name
    except:
        print("An issue occured with getting an app.")

def update_tracker(): #core of the program, calculates the time passed, calls on the save function and updates the entire UI to fit it
    # this entire program basically checks what program you are on every 10 (or however many you set) seconds. This does give some error but the error should be minimal
    global last_check_time, last_app, process_time_minutes, minutestotal
    
    current_time = time.time()
    elapsed = current_time - last_check_time
    last_check_time=current_time

    current_app=get_app()
    
    if current_app not in process_time:
        process_time[current_app] = 0
        time_this_session_minutes[current_app]=0
     
    process_time[current_app] += elapsed
    time_this_session_minutes[current_app] = round(process_time[current_app]/60, 2)
    
    minutestotal=dict(Counter(savedata)+Counter(time_this_session_minutes))
    for item in tree.get_children():
        tree.delete(item)

    for app, total_minutes in minutestotal.items():
        
        session_minutes = time_this_session_minutes.get(app, 0)
    
        total_str = f"{total_minutes/60:.2f} hr"
        session_str = f"{session_minutes:.2f} min"
        icon = get_app_icon(app)
        if icon:
            tree.insert("", "end", image=icon, values=(app, total_str, session_str))
        else:
            tree.insert("", "end", values=(app, total_str, session_str))
    save()
    miku.after(10000, update_tracker) #updates every 10 seconds (10000 miliseconds). Could update every 1 second but I didnt find that really needed especially if you arent focusing on it. 
    
    # pprint(process_time_minutes, width= 1)
    
def save(): #saves it to the json file
    with open(basefilepath+"/totaldata.json", "w") as t:
        json.dump(minutestotal, t)
    
def on_closing(): #when you close the function. Not much to say here
    save()
    furina.stop()
    miku.destroy()

'''def getapps(): #used to provide the app at a certain point. Not used anymore so being commented out
    global minutestotal
    apps = []
    for app, time in minutestotal.items():
        apps.append(app)
    return apps '''

def totaleverything_tts(): # if you want to get all screen time in audio
    global process_time_minutes
    temp = ""
    for app, total_minutes in minutestotal.items():
        temp += app + ", total time " + str(round(total_minutes/60, 2)) + " hours " + "time this session " + str(time_this_session_minutes.get(app, 0)) + " minutes. "
    tts = gtts.gTTS(temp, lang='en', tld="com")
    tts.save(AUDIO_CACHE+"/all.mp3")
    play_audio(AUDIO_CACHE+"/all.mp3")

def mosttimesession_tts(): #if you want to get the most used apps this session
    global time_this_session_minutes
    temp = "Your top 3 used apps this session is: "
    tempdict = getkeyswith3largevalues(time_this_session_minutes)
    for key, time in tempdict.items():
        temp+= key+", time this session "+str(round(time, 2))+" minutes. "
    tts = gtts.gTTS(temp, lang='en', tld="com")
    tts.save(AUDIO_CACHE+"/top3thissession.mp3")
    play_audio(AUDIO_CACHE+"/top3thissession.mp3")

def mosttimealltime_tts(): #if you want to get the most used apps of all time
    global minutestotal
    temp = "Your top 3 used apps of all times is: "
    tempdict = getkeyswith3largevalues(minutestotal)
    for key, time in tempdict.items():
        temp+= key+", time total "+str(round(time/60, 2))+" hours. "
    tts = gtts.gTTS(temp, lang='en', tld="com")
    tts.save(AUDIO_CACHE+"/topalltime.mp3")
    play_audio(AUDIO_CACHE+"/topalltime.mp3")

def getkeyswith3largevalues(fina): #function that takes in a dictionary you pass in to get the ones with the top 3 values.
    toptrey={}
    for key, time in fina.items():
        if isinstance(time, (int, float)):
            toptrey[key] = time

    sorted_items = sorted(toptrey.items(), key=lambda x: x[1], reverse=True)
    toptrey = dict(sorted_items[:3])

    return toptrey

def play_audio(path, on_finish=None): #audio player. Can call a function when done
    def _play():
        pygame.mixer.music.load(path)
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            time.sleep(0.1)
        pygame.mixer.music.unload()
        if on_finish:
            on_finish()  
    
    thread = threading.Thread(target=_play, daemon=True)
    thread.start()

def settimer(): #to begin to setup a timer for a reminder vocally
    tts = gtts.gTTS("How many hours", lang='en', tld="com")
    tts.save(AUDIO_CACHE+"/howmanyhours.mp3")
    play_audio(AUDIO_CACHE+"/howmanyhours.mp3", on_finish=peashooter)

def peashooter():
    print("Starting whisper listener...")
    audio = record_audio(3, 16000)
    print(f"Audio recorded, shape: {audio.shape}, max volume: {audio.max():.4f}")
    print("Transcribing...")
    result = model.transcribe(audio, fp16=False)
    words_spoken = split_wordswithperiod(result['text'])
    print(words_spoken)
    hours = checkint(words_spoken)
    if hours is None:
        tts = gtts.gTTS("Could not recognize the number, would you like to try again.", lang='en', tld="com")
        tts.save(AUDIO_CACHE+"/cannotrecognisenumber.mp3")
        play_audio(AUDIO_CACHE+"/cannotrecognisenumber.mp3", on_finish=yesornohours)
    else:
        settimerminutes(hours)
        

def yesornohours():
    print("Starting whisper listener...")
    audio = record_audio(3, 16000)
    print(f"Audio recorded, shape: {audio.shape}, max volume: {audio.max():.4f}")
    print("Transcribing...")
    result = model.transcribe(audio, fp16=False)
    words_spoken = split_words(result['text'])
    print.pprint(words_spoken)
    if any(equals_ignore_case(w, "yes") for w in words_spoken):
        settimer()
    else:
        settimerminutes(hours=0)

def settimerminutes(hours):
    tts = gtts.gTTS("How many minutes", lang='en', tld="com")
    tts.save(AUDIO_CACHE+"/howmanyminutes.mp3")
    play_audio(AUDIO_CACHE+"/howmanyminutes.mp3", on_finish=lambda: snow_pea(hours))

def snow_pea(hours):
    print("Starting whisper listener...")
    audio = record_audio(3, 16000)
    print(f"Audio recorded, shape: {audio.shape}, max volume: {audio.max():.4f}")
    print("Transcribing...")
    result = model.transcribe(audio, fp16=False)
    words_spoken = split_wordswithperiod(result['text'])
    print(words_spoken)
    minutes = checkint(words_spoken)
    if minutes is None:
        tts = gtts.gTTS("Could not recognize a number, would you like to try again.", lang='en', tld="com")
        tts.save(AUDIO_CACHE+"/cannotrecognisenumber.mp3")
        play_audio(AUDIO_CACHE+"/cannotrecognisenumber.mp3", on_finish=lambda: yesornominutes(hours))
        
    else:
        totaltime=int(hours)*3600000+int(minutes)*60000
        tts = gtts.gTTS(f"Setting a reminder for {hours} hours and {minutes} minutes.", lang="en", tld="com")
        tts.save(AUDIO_CACHE+"/settingreminder.mp3")
        play_audio(AUDIO_CACHE+"/settingreminder.mp3", on_finish=lambda: miku.after(totaltime, timesup))
        

def yesornominutes(hours):
    print("Starting whisper listener...")
    audio = record_audio(3, 16000)
    print(f"Audio recorded, shape: {audio.shape}, max volume: {audio.max():.4f}")
    print("Transcribing...")
    result = model.transcribe(audio, fp16=False)
    words_spoken = split_words(result['text'])
    print(words_spoken)
    if any(equals_ignore_case(w, "yes") for w in words_spoken):
        settimerminutes(hours)
    else:
        if hours==0:
            tts = gtts.gTTS(f"Did not set timer", lang="en", tld="com")
            tts.save(AUDIO_CACHE+"/notset.mp3")
            play_audio(AUDIO_CACHE+"/notset.mp3")

def timesup():
    tts = gtts.gTTS("Time is up!", lang='en', tld="com")
    tts.save(AUDIO_CACHE+"/timesup.mp3")
    play_audio(AUDIO_CACHE+"/timesup.mp3")


def checkint(words):
    for word in words:
        try:
            return w2n.word_to_num(word)
        except ValueError:
            try:
                return float(word)
            except ValueError:
                try:
                    return int(word)
                except ValueError:
                    continue
    return None

def setshutdowntimer():
    tts = gtts.gTTS("Warning. This will shut down your PC when the timer ends and erase all work you have not saved. You can stop the shutdown anytime by closing the app. Do you want to continue? Say yes or no.",lang='en', tld="com")
    tts.save(AUDIO_CACHE + "/shutdownwarning.mp3")
    play_audio(AUDIO_CACHE + "/shutdownwarning.mp3", on_finish=shutdown_yesorno_entry)


def shutdown_yesorno_entry():
    print("Starting whisper listener for shutdown confirmation...")
    audio = record_audio(3, 16000)
    result = model.transcribe(audio, fp16=False)
    words_spoken = split_words(result['text'])
    print(words_spoken)

    if any(equals_ignore_case(w, "yes") for w in words_spoken):
        shutdown_ask_hours()
    else:
        tts = gtts.gTTS("Shutdown timer cancelled.", lang='en', tld="com")
        tts.save(AUDIO_CACHE + "/shutdowncancelled.mp3")
        play_audio(AUDIO_CACHE + "/shutdowncancelled.mp3")


def shutdown_ask_hours():
    tts = gtts.gTTS("How many hours until shutdown?", lang='en', tld="com")
    tts.save(AUDIO_CACHE + "/shutdownhowmanyhours.mp3")
    play_audio(AUDIO_CACHE + "/shutdownhowmanyhours.mp3", on_finish=shutdown_peashooter)


def shutdown_peashooter():
    print("Starting whisper listener for shutdown hours...")
    audio = record_audio(3, 16000)
    result = model.transcribe(audio, fp16=False)
    words_spoken = split_wordswithperiod(result['text'])
    print(words_spoken)

    hours = checkint(words_spoken)
    if hours is None:
        tts = gtts.gTTS("Could not recognize the number, would you like to try again?", lang='en', tld="com")
        tts.save(AUDIO_CACHE + "/shutdowncannotrecognisehours.mp3")
        play_audio(AUDIO_CACHE + "/shutdowncannotrecognisehours.mp3", on_finish=shutdown_yesorno_hours)
    else:
        shutdown_ask_minutes(hours)


def shutdown_yesorno_hours():
    print("Starting whisper listener for shutdown hours retry...")
    audio = record_audio(3, 16000)
    result = model.transcribe(audio, fp16=False)
    words_spoken = split_words(result['text'])
    print.pprint(words_spoken)

    if any(equals_ignore_case(w, "yes") for w in words_spoken):
        shutdown_ask_hours()
    else:
        shutdown_ask_minutes(hours=0)


def shutdown_ask_minutes(hours):
    tts = gtts.gTTS("How many minutes until shutdown?", lang='en', tld="com")
    tts.save(AUDIO_CACHE + "/shutdownhowmanyminutes.mp3")
    play_audio(AUDIO_CACHE + "/shutdownhowmanyminutes.mp3", on_finish=lambda: shutdown_snow_pea(hours))


def shutdown_snow_pea(hours):
    print("Starting whisper listener for shutdown minutes...")
    audio = record_audio(3, 16000)
    result = model.transcribe(audio, fp16=False)
    words_spoken = split_wordswithperiod(result['text'])
    print(words_spoken)

    minutes = checkint(words_spoken)
    if minutes is None:
        tts = gtts.gTTS("Could not recognize a number, would you like to try again?", lang='en', tld="com")
        tts.save(AUDIO_CACHE + "/shutdowncannotrecogniseminutes.mp3")
        play_audio(AUDIO_CACHE + "/shutdowncannotrecogniseminutes.mp3", on_finish=lambda: shutdown_yesorno_minutes(hours))
    else:
        totaltime = hours * 3600 + minutes * 60
        tts = gtts.gTTS(
            f"Shutdown timer set for {hours} hours and {minutes} minutes. "
            "Your PC will shut down when the timer ends.",
            lang="en", tld="com"
        )
        tts.save(AUDIO_CACHE + "/shutdowntimerconfirmed.mp3")
        play_audio(AUDIO_CACHE + "/shutdowntimerconfirmed.mp3", on_finish=lambda: shutdowncomputer(totaltime))


def shutdown_yesorno_minutes(hours):
    print("Starting whisper listener for shutdown minutes retry...")
    audio = record_audio(3, 16000)
    result = model.transcribe(audio, fp16=False)
    words_spoken = split_words(result['text'])
    print(words_spoken)
    if any(equals_ignore_case(w, "yes") for w in words_spoken):
        shutdown_ask_minutes(hours)
    else:
        if hours == 0:
            tts = gtts.gTTS("Shutdown timer not set.", lang="en", tld="com")
            tts.save(AUDIO_CACHE + "/shutdownnotset.mp3")
            play_audio(AUDIO_CACHE + "/shutdownnotset.mp3")

def shutdowncomputer(seconds):
    miku.after(int(seconds*1000), actualshutdown)


def actualshutdown():
    on_closing()
    os.system("shutdown /s /t 1") 

def show_commands():
    global largefont
    popup = tkinter.Toplevel(miku)
    popup.title("Voice Commands")
    popup.geometry("700x500")
    popup.attributes("-topmost", True)

    commands = [
        ("Play total time",     "play  +  total  +  time"),
        ("Top session time",    "top  +  session  +  time"),
        ("Top all time",        "top  +  all  +  time"),
        ("Pause speech",        "pause/stop  +  speech"),
        ("Toggle font",         "toggle  +  text/font"),
        ("Set reminder",        "reminder  +  set"),
        ("Set shutdown timer",  "shutdown/power  +  set"),
        ("Show commands",       "help  +  commands"),
    ]

    tkinter.Label(popup, text="Voice Commands (Ctrl+Alt+R to activate)", font=new_font).pack(pady=10)

    frame = tkinter.Frame(popup)
    frame.pack(fill="both", expand=True, padx=10)

    tkinter.Label(frame, text="Action", font=(None, 20 if largefont else 10, "underline"), anchor="w").grid(row=0, column=0, sticky="w", padx=10)
    tkinter.Label(frame, text="Say these words", font=(None, 20 if largefont else 10, "underline"), anchor="w").grid(row=0, column=1, sticky="w", padx=10)

    for i, (action, phrase) in enumerate(commands, start=1):
        tkinter.Label(frame, text=action, font=new_font, anchor="w").grid(row=i, column=0, sticky="w", padx=10, pady=3)
        tkinter.Label(frame, text=phrase, font=new_font, anchor="w").grid(row=i, column=1, sticky="w", padx=10, pady=3)

def speak_commands():
    commands_text = (
        "Here are the available voice commands. "
        "Say play, total, and time to hear the total time for every app. "
        "Say top, session, and time to hear your most used app this session. "
        "Say top, all, and time to hear your most used app of all time. "
        "Say pause or stop, and speech to stop audio playback. "
        "Say toggle, and text or font to toggle the font size. "
        "Say reminder and set to set a reminder. "
        "Say shutdown or power, and set to set a shutdown timer. "
        "Say help and commands to hear this list again. "
    )
    tts = gtts.gTTS(commands_text, lang="en", tld="com")
    tts.save(AUDIO_CACHE + "/commands.mp3")
    play_audio(AUDIO_CACHE + "/commands.mp3")
MUSIC_END = pygame.USEREVENT + 1
basefilepath = os.path.dirname(os.path.abspath(__file__))

AUDIO_CACHE = basefilepath+"/cache/" #initialise some stuff
os.makedirs(AUDIO_CACHE, exist_ok=True)

pygame.mixer.init()
furina = None #listener
current_keys = set()
process_time={}
timestamp = {}
ICON_DIR = basefilepath+"/app_icons/"
os.makedirs(ICON_DIR, exist_ok=True)
model = whisper.load_model("tiny")
try:
    with open(basefilepath+"/totaldata.json", "r") as t:# if the file exists open it and load it
        process_time_minutes = json.load(t)
except:
    process_time_minutes = {}
savedata=process_time_minutes
time_this_session_minutes = {}
minutestotal=dict(Counter(savedata)+Counter(time_this_session_minutes))
last_app = None
last_check_time = time.time()

miku = tkinter.Tk()
miku.title("Viewer")
miku.geometry("800x700")

top_bar = tkinter.Frame(miku, height=75)
top_bar.pack(fill="x", side="top")
top_bar.pack_propagate(False)

largefont=False

icon_cache={}
exe_cache={}
new_font=(None, 10)

size_btn = tkinter.Button(top_bar, text="Big Text", width=12, wraplength=100, height=2, command=toggle_font)
size_btn.pack(side="left", padx=5, pady=5)

speechbtn=tkinter.Button(top_bar, text="Voice Command", width=12, wraplength=150, height=2, command=lambda: threading.Thread(target=listen_whisper, daemon=True).start())
speechbtn.pack(side="left", padx=5, pady=5)

reminderbtn=tkinter.Button(top_bar, text="Schedule Reminder", width=12, wraplength=100, height=2, command=reminderpopup)
reminderbtn.pack(side="left", padx=5, pady=5)

shutdownbtn= tkinter.Button(top_bar, text="Schedule Shutdown", width=12, wraplength=100, height=2, command=shutdownpopup)
shutdownbtn.pack(side="left", padx=5, pady=5)

helpbtn = tkinter.Button(top_bar, text="Voice Commands", width=12, wraplength=80, height=2, command=show_commands)
helpbtn.pack(side="left", padx=5, pady=5)

sv_ttk.set_theme("dark")
tree = ttk.Treeview(miku, columns=("App", "Hours", "thisSession"), show="tree headings")
tree.column("#0", width=50, stretch=False)
tree.heading("App", text="Application")
tree.heading("Hours", text="Time Opened Total")
tree.heading("thisSession", text="Time This Session")
tree.column("Hours", width=300, minwidth=300)
tree.column("App", width=180, minwidth=180)
tree.column("thisSession", width=300, stretch=False)
tree.pack(fill="both", expand=True)

timetoreminder=0
update_tracker()
startthefckinglistener()
#miku.bind("<FocusIn>", lambda e: startthefckinglistener())
#miku.bind("<FocusOut>", lambda e: stopthefckinglistener())
miku.protocol("WM_DELETE_WINDOW", on_closing)
miku.mainloop()