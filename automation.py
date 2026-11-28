import os
import time
import subprocess
import webbrowser
import threading
import datetime
import platform
import urllib.parse
from pathlib import Path

import psutil

from coding_agent import handle_coding_task
from memory import (
    add_recent_command,
    add_automation_history,
    update_context,
    set_preference,
    get_preference,
)
from permissions import get_permission_level, needs_confirmation
import database
import kill_switch


SAFE_MODE = get_preference("safe_mode", True)
BASE_DIR = Path(__file__).resolve().parent
SCREENSHOT_DIR = BASE_DIR / "screenshots"
APP_COMMANDS = {
    "chrome": {
        "reply_name": "Chrome",
        "paths": [
            r"C:\Program Files\Google\Chrome\Application\chrome.exe",
            r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        ],
    },
    "vscode": {
        "reply_name": "VS Code",
        "paths": [
            str(Path.home() / "AppData" / "Local" / "Programs" / "Microsoft VS Code" / "Code.exe"),
            r"C:\Program Files\Microsoft VS Code\Code.exe",
            r"C:\Program Files (x86)\Microsoft VS Code\Code.exe",
            r"C:\Users\Admin\AppData\Local\Programs\Microsoft VS Code\Code.exe",
        ],
        "commands": [["code"]],
    },
    "vs code": {
        "reply_name": "VS Code",
        "paths": [
            str(Path.home() / "AppData" / "Local" / "Programs" / "Microsoft VS Code" / "Code.exe"),
            r"C:\Program Files\Microsoft VS Code\Code.exe",
            r"C:\Program Files (x86)\Microsoft VS Code\Code.exe",
            r"C:\Users\Admin\AppData\Local\Programs\Microsoft VS Code\Code.exe",
        ],
        "commands": [["code"]],
    },
    "visual studio code": {
        "reply_name": "VS Code",
        "paths": [
            str(Path.home() / "AppData" / "Local" / "Programs" / "Microsoft VS Code" / "Code.exe"),
            r"C:\Program Files\Microsoft VS Code\Code.exe",
            r"C:\Program Files (x86)\Microsoft VS Code\Code.exe",
            r"C:\Users\Admin\AppData\Local\Programs\Microsoft VS Code\Code.exe",
        ],
        "commands": [["code"]],
    },
    "youtube": {
        "reply_name": "YouTube",
        "url": "https://www.youtube.com",
    },
    "google": {
        "reply_name": "Google",
        "url": "https://www.google.com",
    },
    "github": {
        "reply_name": "GitHub",
        "url": "https://www.github.com",
    },
    "gmail": {
        "reply_name": "Gmail",
        "url": "https://mail.google.com",
    },
    "spotify": {
        "reply_name": "Spotify",
        "commands": [["spotify"], ["explorer.exe", "shell:AppsFolder\\SpotifyAB.SpotifyMusic_zpdnekdrzrea0!Spotify"]],
    },
    "calculator": {
        "reply_name": "Calculator",
        "commands": [["calc.exe"]],
    },
    "notepad": {
        "reply_name": "Notepad",
        "commands": [["notepad.exe"]],
    },
    "steam": {
        "reply_name": "Steam",
        "url": "steam://open/main",
        "commands": [["steam"]],
    },
}
FOLDERS = {
    "downloads": [Path.home() / "Downloads"],
    "documents": [Path.home() / "Documents"],
    "desktop": [
        Path(os.environ.get("USERPROFILE", str(Path.home()))) / "Desktop",
        Path.home() / "Desktop",
        Path.home() / "OneDrive" / "Desktop",
    ],
}

pending_dangerous_action = None
PENDING_APPROVAL_DETAILS = None


def handle_automation_command(command):
    if not command:
        return None

    add_recent_command(command)
    normalized = _clean_command(command)
    update_context(active_window=get_active_window_title(), current_task=_context_hint(normalized))

    confirmation_reply = _handle_confirmation(normalized)
    if confirmation_reply:
        return confirmation_reply

    safe_reply = _safe_mode_toggle(normalized)
    if safe_reply:
        return safe_reply

    if not any(normalized.startswith(p) for p in ("execute terminal", "terminal command", "run command")):
        coding_reply = handle_coding_task(normalized)
        if coding_reply:
            add_automation_history({
                "command": command,
                "reply": coding_reply,
                "permission": get_permission_level(command),
            })
            return coding_reply

    if normalized.startswith("search youtube for") and "play first" in normalized:
        query = normalized.replace("search youtube for", "").replace("and play first", "").strip()
        return search_youtube_and_play(query)

    app_name = _target_after_prefix(normalized, "open", APP_COMMANDS)
    if app_name:
        reply = open_application(app_name)
        _record_history(command, reply)
        return reply

    folder_name = _target_after_prefix(normalized, "open", FOLDERS)
    if folder_name:
        reply = open_folder(folder_name)
        _record_history(command, reply)
        return reply

    if normalized in ("open explorer", "open file explorer"):
        reply = open_explorer()
        _record_history(command, reply)
        return reply

    if normalized.startswith("search google for") or normalized.startswith("google search for"):
        query = normalized.replace("search google for", "").replace("google search for", "").strip()
        reply = search_google(query)
        _record_history(command, reply)
        return reply

    if normalized.startswith("search youtube for") or normalized.startswith("youtube search for"):
        query = normalized.replace("search youtube for", "").replace("youtube search for", "").strip()
        reply = search_youtube(query)
        _record_history(command, reply)
        return reply

    if normalized in (
        "shutdown computer", "shut down computer", "shutdown pc", "shut down pc", "shutdown", "shut down"
    ):
        return request_dangerous_confirmation("shutdown")

    if normalized in ("restart computer", "restart pc", "reboot computer", "reboot pc", "restart", "reboot"):
        return request_dangerous_confirmation("restart")

    if "take screenshot" in normalized or "capture screenshot" in normalized:
        reply = take_screenshot()
        _record_history(command, reply)
        return reply

    if normalized in ("minimize window", "minimise window", "minimize current window", "minimise current window"):
        reply = minimize_window()
        _record_history(command, reply)
        return reply

    if normalized in ("maximize window", "maximise window", "maximize current window", "maximise current window"):
        reply = maximize_window()
        _record_history(command, reply)
        return reply

    if normalized in ("close window", "close current window"):
        reply = close_window()
        _record_history(command, reply)
        return reply

    if normalized.startswith("type "):
        text = command.strip()[len("type "):].strip()
        reply = type_text(text)
        _record_history(command, reply)
        return reply

    if normalized in ("lock computer", "lock pc", "lock screen"):
        reply = lock_computer()
        _record_history(command, reply)
        return reply

    if normalized.startswith("install ") or normalized.startswith("pip install"):
        reply = execute_terminal_command(normalized)
        _record_history(command, reply)
        return reply

    if normalized.startswith("create virtual environment") or normalized.startswith("create venv"):
        reply = execute_terminal_command(normalized)
        _record_history(command, reply)
        return reply

    if normalized.startswith("run python app") or normalized.startswith("run flask app"):
        reply = execute_terminal_command(normalized)
        _record_history(command, reply)
        return reply

    if normalized.startswith("execute terminal") or normalized.startswith("terminal command"):
        reply = execute_terminal_command(normalized.replace("execute terminal", "").replace("terminal command", "").strip())
        _record_history(command, reply)
        return reply

    if normalized in ("move mouse left", "move mouse right", "move mouse up", "move mouse down"):
        reply = control_mouse(normalized)
        _record_history(command, reply)
        return reply

    if normalized in ("click", "double click", "right click"):
        reply = click_mouse(normalized)
        _record_history(command, reply)
        return reply

    if normalized in ("scroll down", "scroll up"):
        reply = scroll_page(normalized)
        _record_history(command, reply)
        return reply

    if normalized in ("press enter", "press escape", "press ctrl s", "press alt tab"):
        reply = control_keyboard(normalized)
        _record_history(command, reply)
        return reply

    if normalized in ("open downloads", "open documents", "open desktop"):
        folder_name = normalized.replace("open ", "")
        reply = open_folder(folder_name)
        _record_history(command, reply)
        return reply

    return None


def _record_history(command, reply):
    add_automation_history({
        "command": command,
        "reply": reply,
        "permission": get_permission_level(command),
        "safe_mode": SAFE_MODE,
    })
    try:
        database.save_automation_log(
            command,
            reply,
            permission=get_permission_level(command),
            safe_mode=SAFE_MODE,
        )
    except Exception as ex:
        print(f"[DB] save_automation_log failed: {ex}")


def _safe_mode_toggle(normalized):
    global SAFE_MODE
    if normalized in ("safe mode on", "enable safe mode"):
        SAFE_MODE = True
        set_preference("safe_mode", True)
        return "Safe mode is now enabled sir. All dangerous actions will require confirmation."

    if normalized in ("safe mode off", "disable safe mode"):
        SAFE_MODE = False
        set_preference("safe_mode", False)
        return "Safe mode is now disabled sir."

    return None


def get_active_window_title():
    try:
        import pygetwindow as gw

        window = gw.getActiveWindow()
        if window:
            return window.title
    except Exception:
        pass
    return None


def _context_hint(normalized):

    coding_keywords = (
        "create",
        "build",
        "make",
        "generate",
        "develop",
        "project",
        "website",
        "web app",
        "app",
        "portal",
        "dashboard",
        "system",
        "management",
        "crm",
        "calculator",
        "ai",
        "bot",
        "chatbot",
        "clone",
        "game",
        "python",
        "flask",
        "django",
        "html",
        "css",
        "javascript",
        "react",
        "frontend",
        "backend",
        "fullstack",
        "api",
        "database",
        "mysql",
        "login",
        "signup",
        "authentication",
        "ecommerce",
        "alumni",
        "school",
        "college",
        "hospital",
        "portfolio",
        "todo",
        "music player",
        "video player",
        "weather app",
        "notes app"
    )

    browser_keywords = (
        "search",
        "google",
        "youtube",
        "browser",
        "open website",
        "open youtube",
        "open google",
        "github",
        "stackoverflow"
    )

    desktop_keywords = (
        "open",
        "close",
        "minimize",
        "maximize",
        "switch window",
        "take screenshot",
        "explorer",
        "desktop",
        "downloads",
        "documents",
        "folder"
    )

    if any(keyword in normalized for keyword in coding_keywords):
        return "coding task"

    elif any(keyword in normalized for keyword in browser_keywords):
        return "browser automation"

    elif any(keyword in normalized for keyword in desktop_keywords):
        return "desktop automation"

    return "general ai"


def open_explorer():
    try:
        subprocess.Popen(["explorer.exe"], shell=False)
        return "Opening File Explorer sir."
    except Exception as ex:
        print("[ERROR] Explorer failed:", ex)
        return "Sorry sir, I could not open Explorer."


def search_youtube_and_play(query):
    if not query:
        return "Sir, please tell me what to search on YouTube."

    url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(query)
    webbrowser.open(url)
    try:
        import pyautogui

        time.sleep(4)
        pyautogui.click(400, 300)
        return f"Searching YouTube for {query} and attempting to play the first video sir."
    except Exception:
        return f"Searching YouTube for {query} sir. Please play the first video manually if needed."


def execute_safe_terminal(command_text: str, timeout: int = 20, cwd=None):
    """Synchronously executes a terminal command via subprocess.Popen + proc.wait(timeout=20)
    with Dead-Man timeout tracking in kill_switch.ACTIVE_SUBPROCESSES.
    """
    kill_switch.check_kill_switch()
    cmd = str(command_text or "").strip()
    proc = None
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=cwd,
            shell=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        kill_switch.register_subprocess(proc)
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            if proc:
                try:
                    proc.kill()
                except Exception:
                    pass
                try:
                    proc.wait(timeout=5)
                except Exception:
                    pass
                kill_switch.unregister_subprocess(proc)
            kill_switch.trigger_kill_switch("Dead-Man's Timer: Subprocess hung >20s", auto_rollback=True)
            print("[KILL SWITCH] ⛔ AUTO_KILL_DEADMAN_TRIGGERED")
            try:
                import agent_core
                agent_core.emit_live_event("KILL", "[KILL SWITCH] ⛔ AUTO_KILL_DEADMAN_TRIGGERED")
            except Exception:
                pass
            return "[DEAD-MAN AUTO-KILL] Subprocess exceeded 20s hang limit and was automatically terminated."

        kill_switch.unregister_subprocess(proc)
        out = stdout.strip() if stdout else stderr.strip()
        return out if out else f"Command completed with exit code {proc.returncode}."
    except Exception as ex:
        if proc:
            kill_switch.unregister_subprocess(proc)
        return f"[ERROR] Subprocess failed: {ex}"


def _run_subprocess(command, cwd=None, timeout=20):
    return execute_safe_terminal(command, timeout=timeout, cwd=cwd)


def execute_terminal_command(command_text):
    normalized = command_text.lower().strip()
    if needs_confirmation(normalized, SAFE_MODE):
        reply = request_dangerous_confirmation(normalized)
        try:
            database.save_terminal_history(command_text, reply)
        except Exception as ex:
            print(f"[DB] save_terminal_history failed: {ex}")
        return reply

    if normalized.startswith("install ") or normalized.startswith("pip install"):
        package = normalized.replace("install", "").replace("pip install", "").strip()
        if not package:
            reply = "Sir, please tell me which package to install."
            try:
                database.save_terminal_history(command_text, reply)
            except Exception as ex:
                print(f"[DB] save_terminal_history failed: {ex}")
            return reply
        res = execute_safe_terminal(f"pip install {package}")
        try:
            database.save_terminal_history(command_text, str(res))
        except Exception as ex:
            print(f"[DB] save_terminal_history failed: {ex}")
        return res

    if normalized.startswith("create virtual environment") or normalized.startswith("create venv"):
        folder = normalized.replace("create virtual environment", "").replace("create venv", "").strip()
        folder = folder or "venv"
        target = Path.cwd() / folder
        res = execute_safe_terminal(f"python -m venv \"{target}\"")
        try:
            database.save_terminal_history(command_text, str(res))
        except Exception as ex:
            print(f"[DB] save_terminal_history failed: {ex}")
        return res

    if normalized.startswith("run python app") or normalized.startswith("run flask app"):
        res = execute_safe_terminal("python app.py")
        try:
            database.save_terminal_history(command_text, str(res))
        except Exception as ex:
            print(f"[DB] save_terminal_history failed: {ex}")
        return res

    if normalized:
        res = execute_safe_terminal(command_text)
        try:
            database.save_terminal_history(command_text, str(res))
        except Exception as ex:
            print(f"[DB] save_terminal_history failed: {ex}")
        return res

    reply = "Sir, I could not understand the terminal command."
    try:
        database.save_terminal_history(command_text, reply)
    except Exception as ex:
        print(f"[DB] save_terminal_history failed: {ex}")
    return reply


def control_mouse(normalized):
    try:
        import pyautogui

        if "left" in normalized:
            pyautogui.moveRel(-100, 0, duration=0.25)
            return "Moving mouse left sir."
        if "right" in normalized:
            pyautogui.moveRel(100, 0, duration=0.25)
            return "Moving mouse right sir."
        if "up" in normalized:
            pyautogui.moveRel(0, -100, duration=0.25)
            return "Moving mouse up sir."
        if "down" in normalized:
            pyautogui.moveRel(0, 100, duration=0.25)
            return "Moving mouse down sir."
    except Exception as ex:
        print("[ERROR] Mouse move failed:", ex)
    return "Sorry sir, I could not move the mouse."


def click_mouse(normalized):
    try:
        import pyautogui

        if "double" in normalized:
            pyautogui.doubleClick()
            return "Double click performed sir."
        if "right" in normalized:
            pyautogui.rightClick()
            return "Right click performed sir."
        pyautogui.click()
        return "Click performed sir."
    except Exception as ex:
        print("[ERROR] Mouse click failed:", ex)
        return "Sorry sir, I could not perform the mouse click."


def scroll_page(normalized):
    try:
        import pyautogui

        if "down" in normalized:
            pyautogui.scroll(-300)
            return "Scrolling down sir."
        if "up" in normalized:
            pyautogui.scroll(300)
            return "Scrolling up sir."
    except Exception as ex:
        print("[ERROR] Scroll failed:", ex)
    return "Sorry sir, I could not scroll."


def control_keyboard(normalized):
    try:
        import keyboard

        if "enter" in normalized:
            keyboard.press_and_release("enter")
            return "Pressed enter sir."
        if "escape" in normalized:
            keyboard.press_and_release("esc")
            return "Pressed escape sir."
        if "ctrl s" in normalized:
            keyboard.press_and_release("ctrl+s")
            return "Pressed ctrl s sir."
        if "alt tab" in normalized:
            keyboard.press_and_release("alt+tab")
            return "Pressed alt tab sir."
    except Exception:
        try:
            import pyautogui

            if "enter" in normalized:
                pyautogui.press("enter")
                return "Pressed enter sir."
            if "escape" in normalized:
                pyautogui.press("esc")
                return "Pressed escape sir."
            if "ctrl s" in normalized:
                pyautogui.hotkey("ctrl", "s")
                return "Pressed ctrl s sir."
            if "alt tab" in normalized:
                pyautogui.hotkey("alt", "tab")
                return "Pressed alt tab sir."
        except Exception as ex:
            print("[ERROR] Keyboard control failed:", ex)
    return "Sorry sir, I could not perform the keyboard action."


def _handle_confirmation(normalized):
    global pending_dangerous_action, PENDING_APPROVAL_DETAILS
    if not pending_dangerous_action:
        return None

    action = pending_dangerous_action
    if normalized in (f"confirm {action}", "confirm", "yes", "yes sir", "do it"):
        pending_dangerous_action = None
        PENDING_APPROVAL_DETAILS = None
        return execute_dangerous_action(action)

    if normalized in ("cancel", "cancel it", "no", "no sir", "stop"):
        pending_dangerous_action = None
        PENDING_APPROVAL_DETAILS = None
        return f"{action.title()} cancelled sir."

    return None


def request_dangerous_confirmation(action):
    global pending_dangerous_action, PENDING_APPROVAL_DETAILS
    if SAFE_MODE:
        pending_dangerous_action = action
        PENDING_APPROVAL_DETAILS = {
            "action": action,
            "risk_tier": "DANGEROUS",
            "blast_radius": "System power state / active processes" if action in ("shutdown", "restart") else "Permanent disk modification",
            "command": action,
        }
        return f"{action.title()} requires confirmation sir. Please say confirm {action}."
    return execute_dangerous_action(action)


def _target_after_prefix(command, prefix, targets):
    if not command.startswith(prefix + " "):
        return None

    requested = command[len(prefix):].strip()
    if requested.endswith(" folder"):
        requested = requested[: -len(" folder")].strip()
    if requested.endswith(" app"):
        requested = requested[: -len(" app")].strip()

    for target in sorted(targets, key=len, reverse=True):
        if requested == target:
            return target
    return None


def open_application(app_name):
    try:
        app_name = app_name.lower().strip()
        if app_name not in APP_COMMANDS:
            return f"Sorry sir, I don't know how to open {app_name}."

        app_config = APP_COMMANDS[app_name]
        reply_name = app_config.get("reply_name", app_name)

        if "url" in app_config:
            webbrowser.open(app_config["url"])
            return f"Opening {reply_name} sir."

        if "paths" in app_config:
            for path in app_config["paths"]:
                if os.path.exists(path):
                    subprocess.Popen([path], shell=False)
                    return f"Opening {reply_name} sir."

        if "commands" in app_config:
            for cmd in app_config["commands"]:
                try:
                    subprocess.Popen(cmd, shell=False)
                    return f"Opening {reply_name} sir."
                except Exception:
                    continue

        return f"Sorry sir, I could not find {reply_name}."
    except Exception as ex:
        print(f"[ERROR] Opening application failed: {ex}")
        return f"Sorry sir, I could not open {app_name}."


def open_folder(folder_name):
    try:
        folder_name = folder_name.lower().strip()
        if folder_name not in FOLDERS:
            return f"Sorry sir, I don't know the path to {folder_name}."

        folder_paths = FOLDERS[folder_name]
        for path in folder_paths:
            if path.exists():
                subprocess.Popen(["explorer.exe", str(path)], shell=False)
                return f"Opening {folder_name.title()} folder sir."

        return f"Sorry sir, I could not find the {folder_name} folder."
    except Exception as ex:
        print(f"[ERROR] Opening folder failed: {ex}")
        return f"Sorry sir, I could not open {folder_name}."


def search_google(query):
    try:
        if not query:
            return "Sir, please tell me what to search."
        url = "https://www.google.com/search?q=" + urllib.parse.quote_plus(query)
        webbrowser.open(url)
        return f"Searching Google for {query} sir."
    except Exception as ex:
        print(f"[ERROR] Google search failed: {ex}")
        return f"Sorry sir, I could not search Google for {query}."


def search_youtube(query):
    try:
        if not query:
            return "Sir, please tell me what to search on YouTube."
        url = "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(query)
        webbrowser.open(url)
        return f"Searching YouTube for {query} sir."
    except Exception as ex:
        print(f"[ERROR] YouTube search failed: {ex}")
        return f"Sorry sir, I could not search YouTube for {query}."


def cleanup_old_screenshots(keep: int = 30) -> int:
    """Overnight Disk Retention Guard: Retains latest 'keep' screenshots in screenshots/.
    Prunes older images to prevent unbounded disk growth during overnight monitoring.
    """
    if not SCREENSHOT_DIR.exists():
        return 0
    try:
        shots = [p for p in SCREENSHOT_DIR.glob("screenshot_*.png") if p.is_file()]
        shots.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        if len(shots) <= keep:
            return 0
        removed = 0
        for old_shot in shots[keep:]:
            try:
                old_shot.unlink(missing_ok=True)
                removed += 1
            except Exception as e:
                print(f"[SCREENSHOT CLEANUP] Error unlinking {old_shot.name}: {e}")
        if removed > 0:
            print(f"[SCREENSHOT CLEANUP] Pruned {removed} old screenshots. Retained latest {keep}.")
        return removed
    except Exception as exc:
        print(f"[SCREENSHOT CLEANUP] General error: {exc}")
        return 0


def take_screenshot():
    try:
        SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
        cleanup_old_screenshots(keep=30)
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = SCREENSHOT_DIR / f"screenshot_{timestamp}.png"

        # Set DPI awareness for Windows 11 high-DPI scaling support
        try:
            import ctypes
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except Exception:
            try:
                import ctypes
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass

        screenshot = None
        # Primary: Pillow ImageGrab with all_screens=True
        try:
            from PIL import ImageGrab
            screenshot = ImageGrab.grab(all_screens=True)
        except Exception as e_pil:
            print(f"[SCREENSHOT] ImageGrab attempt: {e_pil}")

        # Fallback: PyAutoGUI
        if screenshot is None:
            try:
                import pyautogui
                screenshot = pyautogui.screenshot()
            except Exception as e_gui:
                print(f"[SCREENSHOT] PyAutoGUI attempt: {e_gui}")

        if screenshot is None:
            raise RuntimeError("All screenshot capture methods failed")

        screenshot.save(str(filename))

        # Open the image so the user immediately sees it on screen
        try:
            os.startfile(str(filename))
        except Exception:
            pass

        result = f"Screenshot saved and opened: {filename}"
        try:
            database.save_screenshot(str(filename), "Screenshot captured by Arrax")
        except Exception as ex:
            print(f"[DB] save_screenshot failed: {ex}")
        return result
    except Exception as ex:
        print(f"[ERROR] Screenshot failed: {ex}")
        return "Sorry sir, I could not take a screenshot."


def minimize_window():
    try:
        import pygetwindow as gw
        window = gw.getActiveWindow()
        if window:
            window.minimize()
            return "Window minimized sir."
        return "Sorry sir, I could not minimize the window."
    except Exception as ex:
        print(f"[ERROR] Minimize failed: {ex}")
        return "Sorry sir, I could not minimize the window."


def maximize_window():
    try:
        import pygetwindow as gw
        window = gw.getActiveWindow()
        if window:
            window.maximize()
            return "Window maximized sir."
        return "Sorry sir, I could not maximize the window."
    except Exception as ex:
        print(f"[ERROR] Maximize failed: {ex}")
        return "Sorry sir, I could not maximize the window."


def close_window():
    try:
        import pygetwindow as gw
        window = gw.getActiveWindow()
        if window:
            window.close()
            return "Window closed sir."
        return "Sorry sir, I could not close the window."
    except Exception as ex:
        print(f"[ERROR] Close window failed: {ex}")
        return "Sorry sir, I could not close the window."


def type_text(text):
    try:
        import pyautogui
        pyautogui.typewrite(text, interval=0.05)
        return f"Typed {text} sir."
    except Exception as ex:
        print(f"[ERROR] Type text failed: {ex}")
        return "Sorry sir, I could not type the text."


def lock_computer():
    try:
        if platform.system() == "Windows":
            subprocess.Popen(["rundll32.exe", "user32.dll,LockWorkStation"], shell=False)
            return "Computer locked sir."
        else:
            return "Sorry sir, lock command is only supported on Windows."
    except Exception as ex:
        print(f"[ERROR] Lock computer failed: {ex}")
        return "Sorry sir, I could not lock the computer."


def execute_dangerous_action(action):
    try:
        action = action.lower().strip()
        if action == "shutdown":
            subprocess.Popen(["shutdown", "/s", "/t", "30", "/c", "Computer will shut down in 30 seconds"], shell=False)
            return "Shutting down computer in 30 seconds sir."
        elif action == "restart":
            subprocess.Popen(["shutdown", "/r", "/t", "30", "/c", "Computer will restart in 30 seconds"], shell=False)
            return "Restarting computer in 30 seconds sir."
        return f"Sorry sir, I don't know how to {action}."
    except Exception as ex:
        print(f"[ERROR] Dangerous action failed: {ex}")
        return f"Sorry sir, I could not execute {action}."


def _clean_command(command):
    return _strip_wake_prefix(command.lower().strip())


def _strip_wake_prefix(command):
    for prefix in ("arrax ", "hey arrax ", "jarvis "):
        if command.lower().startswith(prefix):
            return command[len(prefix):].strip()
    return command
