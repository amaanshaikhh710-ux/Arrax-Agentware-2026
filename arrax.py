import pyttsx3
import speech_recognition as sr
import datetime
import os
import webbrowser
import wikipedia
from requests import get
import pywhatkit as kit
import pyautogui
import time
import psutil  # ✅ for battery + system info
from pycaw.pycaw import AudioUtilities, IAudioEndpointVolume
import screen_brightness_control as sbc
import ctypes
import comtypes
import threading

# Initialize text-to-speech
engine = pyttsx3.init('sapi5')
voices = engine.getProperty('voices')
engine.setProperty('voice', voices[0].id)

# Lock for thread-safe TTS
tts_lock = threading.Lock()

def speak(audio):
    with tts_lock:
        engine.say(audio)
        print(audio)
        engine.runAndWait()

def take_command():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("Listening...")
        r.pause_threshold = 1
        r.adjust_for_ambient_noise(source)
        try:
            audio = r.listen(source, timeout=5, phrase_time_limit=7)
            print("Recognizing...")
            query = r.recognize_google(audio, language='en-in')
            print(f"User said: {query}")
            return query.lower()
        except Exception:
            speak("Say that again please...")
            return None

def wish():
    hour = datetime.datetime.now().hour
    if 0 <= hour < 12:
        greet = "Good morning"
    elif 12 <= hour < 17:
        greet = "Good afternoon"
    else:
        greet = "Good evening"
    full_greeting = (
        f"{greet}, {os.getenv('ARRAX_USER_NAME', 'Sir').strip() or 'Sir'}. I am ARRAX, your autonomous desktop guardian. Please tell me how I can help you."
    )
    speak(full_greeting)

# ✅ WhatsApp contacts dictionary
contacts = {
    "abbu": "+919967419910",
    "amaan": "+918097797494",
    "mom": "+918356075433",
}

def listen_whatsapp_message():
    recognizer = sr.Recognizer()
    with sr.Microphone() as source:
        print("🎤 Speak your WhatsApp message:")
        recognizer.adjust_for_ambient_noise(source)
        audio = recognizer.listen(source)
        try:
            text = recognizer.recognize_google(audio)
            print("You said:", text)
            return text
        except:
            print("❌ Could not understand.")
            return ""

def send_whatsapp(number, message):
    kit.sendwhatmsg_instantly(number, message, wait_time=15, tab_close=False)
    time.sleep(20)  # wait for WhatsApp Web
    pyautogui.press("enter")
    print("✅ Message sent!")

def system_info():
    battery = psutil.sensors_battery()
    cpu = psutil.cpu_percent(interval=1)
    ram = psutil.virtual_memory().percent

    if battery:
        speak(f"Battery is at {battery.percent} percent")
        if battery.power_plugged:
            speak("Charger is connected.")
        else:
            speak("Charger is not connected.")
    speak(f"CPU is at {cpu} percent usage")
    speak(f"RAM is at {ram} percent usage")

def set_volume(change):
    devices = AudioUtilities.GetSpeakers()
    interface = devices.Activate(
        IAudioEndpointVolume._iid_, comtypes.CLSCTX_ALL, None)
    volume = ctypes.cast(interface, ctypes.POINTER(IAudioEndpointVolume))
    current = volume.GetMasterVolumeLevelScalar()
    if change == 'up':
        new = min(current + 0.1, 1.0)
    else:
        new = max(current - 0.1, 0.0)
    volume.SetMasterVolumeLevelScalar(new, None)
    return int(new * 100)



# ================= MAIN PROGRAM =================
if __name__ == "__main__":
    wish()
    while True:
        query = take_command()
        if not query:
            continue

        if "open notepad" in query:
            os.startfile("C:\\Windows\\system32\\notepad.exe")
        elif "open youtube" in query:
            speak("Opening YouTube")
            webbrowser.open("https://www.youtube.com")
            continue
        elif "ip address" in query:
            ip = get('https://api.ipify.org').text
            speak(f"Your IP address is {ip}")
        elif "wikipedia" in query:
            speak("Searching Wikipedia...")
            query = query.replace("wikipedia", "")
            results = wikipedia.summary(query, sentences=2)
            speak("According to Wikipedia")
            speak(results)
            print(results)
        elif "open facebook" in query:
            webbrowser.open("https://www.facebook.com")
        elif "open instagram" in query:
            webbrowser.open("https://www.instagram.com")
        elif "open google" in query:
            speak("Sir, what should I search on Google?")
            cm = take_command()
            if cm:
                webbrowser.open(f"https://www.google.com/search?q={cm}")

        # ✅ WhatsApp messaging
        elif "send message" in query:
            speak("Whom should I send the message to?")
            name = take_command()
            if name and name in contacts:
                speak(f"What should I send to {name}?")
                msg = listen_whatsapp_message()
                if msg:
                    send_whatsapp(contacts[name], msg)
                    speak(f"Message sent to {name}.")
                else:
                    speak("No message to send.")
            else:
                speak("Sorry, contact not found in your saved list.")

        # ✅ Time feature
        elif "the time" in query or "what's the time" in query:
            strTime = datetime.datetime.now().strftime("%I:%M %p")
            speak(f"Sir, the time is {strTime}")

        # ✅ System info
        elif "system status" in query or "battery" in query:
            system_info()

        elif "play songs on youtube" in query:
            kit.playonyt("see u again")

        # ✅ Volume control
        elif "increase volume" in query:
            vol = set_volume('up')
            speak(f"Volume increased to {vol} percent.")
        elif "decrease volume" in query:
            vol = set_volume('down')
            speak(f"Volume decreased to {vol} percent.")

      

        # ✅ Proper shutdown
        elif "exit" in query or "quit" in query or "stop" in query:
            speak("Shutting down sir. Have a great day!")
            break

        else:
            speak("Command not recognized. Please try again.")

        # 🔹 No auto-shutdown on 'no thanks'
        speak("Sir, do you have any other work?")
