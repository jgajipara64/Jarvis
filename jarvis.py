import datetime
import difflib
import os
import time
import webbrowser
from pathlib import Path

import pyttsx3
import speech_recognition as sr

WAKE_WORD = "jarvis"
AWAKE_SECONDS = 15

# ---------------------------------------------------------------------------
# YOUR OWN SHORTCUTS  (edit these!)
# Say "Jarvis, open <name>". Targets can be an app, folder, file or website.
# Use raw strings (r"...") for Windows paths.
# ---------------------------------------------------------------------------
HOME = Path.home()
CUSTOM = {
    "notepad": "notepad.exe",
    "calculator": "calc.exe",
    "command prompt": "cmd.exe",
    "task manager": "taskmgr.exe",
    "downloads": str(HOME / "Downloads"),
    "documents": str(HOME / "Documents"),
    "desktop": str(HOME / "Desktop"),
    "pictures": str(HOME / "Pictures"),
    "music": str(HOME / "Music"),
    "jarvis folder": r"F:\Jarvis",
    "spotify": "spotify:",
    # r"C:\Games\Valorant\VALORANT.exe" style entries:
    # "my game": r"D:\Games\MyGame\game.exe",
    # "my resume": r"D:\Docs\resume.pdf",
}

WEBSITES = {
    "youtube": "https://www.youtube.com",
    "google": "https://www.google.com",
    "gmail": "https://mail.google.com",
    "github": "https://github.com",
    "chatgpt": "https://chatgpt.com",
    "claude": "https://claude.ai",
}

# ---------------------------------------------------------------------------
# Automatic index of installed programs (Start Menu shortcuts)
# ---------------------------------------------------------------------------
START_MENU_DIRS = [
    os.path.join(os.environ.get("PROGRAMDATA", ""), r"Microsoft\Windows\Start Menu\Programs"),
    os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs"),
]


def build_app_index() -> dict:
    index = {}
    for base in START_MENU_DIRS:
        for root, _, files in os.walk(base):
            for f in files:
                if f.lower().endswith(".lnk"):
                    index[f[:-4].lower()] = os.path.join(root, f)
    return index


APP_INDEX = build_app_index()

engine = pyttsx3.init()
engine.setProperty("rate", 175)
recognizer = sr.Recognizer()
recognizer.operation_timeout = 10  # give up if Google does not answer in 10s


def speak(text: str) -> None:
    print(f"Jarvis: {text}")
    engine.say(text)
    engine.runAndWait()


def listen() -> str:
    """Listen once from the microphone and return lowercase text ('' on failure)."""
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        print("Listening...")
        try:
            audio = recognizer.listen(source, timeout=5, phrase_time_limit=8)
            text = recognizer.recognize_google(audio).lower()
            print(f"You: {text}")
            return text
        except (sr.WaitTimeoutError, sr.UnknownValueError):
            return ""
        except sr.RequestError as e:
            print(f"Speech service problem: {e}")
            return ""


def best_match(name: str, choices: dict):
    """Return the key in choices that best matches name, or None."""
    if name in choices:
        return name
    # name contained in a key, or a key contained in name
    for key in choices:
        if name in key or key in name:
            return key
    close = difflib.get_close_matches(name, list(choices), n=1, cutoff=0.6)
    return close[0] if close else None


def open_target(name: str) -> None:
    name = name.strip().replace("the ", "", 1).strip()
    if not name:
        speak("What should I open?")
        return

    key = best_match(name, WEBSITES)
    if key:
        speak(f"Opening {key}")
        webbrowser.open(WEBSITES[key])
        return

    key = best_match(name, CUSTOM)
    if key:
        speak(f"Opening {key}")
        os.startfile(CUSTOM[key])
        return

    key = best_match(name, APP_INDEX)
    if key:
        speak(f"Opening {key}")
        os.startfile(APP_INDEX[key])
        return

    speak(f"I couldn't find {name} on this computer.")


def handle(command: str) -> bool:
    """Run a command. Return False to quit."""
    try:
        if command.startswith("open "):
            open_target(command[len("open "):])
        elif "time" in command:
            speak(datetime.datetime.now().strftime("It is %I:%M %p"))
        elif "date" in command:
            speak(datetime.datetime.now().strftime("Today is %A, %d %B %Y"))
        elif command.startswith("search for"):
            query = command.replace("search for", "", 1).strip()
            speak(f"Searching for {query}")
            webbrowser.open(f"https://www.google.com/search?q={query}")
        elif "shutdown" in command:
            speak("Shutting down in 10 seconds")
            os.system("shutdown /s /t 10")
        elif any(w in command for w in ("exit", "quit", "goodbye")):
            speak("Goodbye")
            return False
        else:
            speak("Sorry, I don't know that command yet.")
    except Exception as e:
        speak("Sorry, something went wrong.")
        print(f"Error: {e}")
    return True


def main() -> None:
    print(f"Found {len(APP_INDEX)} installed programs.")
    speak("Jarvis online.")
    running = True
    awake_until = 0.0  # no wake word needed until this time

    while running:
        heard = listen()
        if not heard:
            continue

        if WAKE_WORD in heard:
            command = heard.split(WAKE_WORD, 1)[1].strip()
            if not command:
                speak("Yes?")
                awake_until = time.time() + AWAKE_SECONDS
                continue
        elif time.time() < awake_until:
            command = heard
        else:
            continue

        running = handle(command)
        awake_until = time.time() + AWAKE_SECONDS


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nStopped.")
    except BaseException:
        import traceback

        with open("jarvis_error.log", "w") as f:
            traceback.print_exc(file=f)
        traceback.print_exc()
        input("\nCrashed. Press Enter to close...")