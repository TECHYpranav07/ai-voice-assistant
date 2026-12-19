import os
import json
import re
import logging
from typing import Tuple, Dict, Any

import utils
import remote_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("CommandRouter")

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")

def load_config() -> dict:
    try:
        if os.path.exists(CONFIG_PATH):
            with open(CONFIG_PATH, "r") as f:
                return json.load(f)
    except Exception as e:
        logger.error(f"Error loading config: {e}")
    return {
        "linux_host": "",
        "linux_port": 8000,
        "remote_enabled": False
    }

def classify_intent(text: str) -> Dict[str, Any]:
    """
    Classifies the user input to detect the target, action, and parameters.
    
    Examples:
        "Open archive on Linux" -> {"target": "linux", "action": "open_archive", "parameters": {}}
        "Open Chrome" -> {"target": "local", "action": "open_chrome", "parameters": {}}
    """
    text_lower = text.lower().strip()
    
    # 1. Detect target
    target = "local"
    if "on linux" in text_lower or "on the linux" in text_lower:
        target = "linux"
        # strip target keyword
        text_lower = text_lower.replace("on linux", "").replace("on the linux", "").strip()
    elif "remotely" in text_lower or "remote" in text_lower:
        target = "linux"
        text_lower = text_lower.replace("remotely", "").replace("remote", "").strip()

    # 2. Extract action mapping
    action = "unknown"
    parameters = {}

    # Local & Remote action classifier heuristics
    if "chrome" in text_lower:
        action = "open_chrome"
    elif "youtube" in text_lower:
        action = "open_youtube"
    elif "google" in text_lower:
        action = "open_google"
    elif "vscode" in text_lower or "vs code" in text_lower:
        action = "open_vscode"
    elif "downloads" in text_lower:
        action = "open_downloads"
    elif "documents" in text_lower:
        action = "open_documents"
    elif "archive" in text_lower:
        action = "open_archive"
    elif "move ai vault" in text_lower or "move_ai_vault" in text_lower:
        action = "move_ai_vault"
    elif "screenshot" in text_lower or "capture screen" in text_lower:
        action = "screenshot"
    elif "weather" in text_lower:
        action = "weather"
        # Extract city if possible
        match = re.search(r'weather in\s+([a-zA-Z\s]+)', text_lower)
        if match:
            parameters["city"] = match.group(1).strip()
    elif "status" in text_lower or "diagnostic" in text_lower:
        action = "system_status"
    elif "time" in text_lower:
        action = "time"
    elif "battery" in text_lower or "charge" in text_lower:
        action = "battery"
    elif "volume up" in text_lower:
        action = "volume_up"
    elif "volume down" in text_lower:
        action = "volume_down"
    elif "mute" in text_lower:
        action = "mute"
    elif text_lower.startswith("type ") or text_lower.startswith("write "):
        action = "ghost_type"
        parameters["prompt"] = text.split(" ", 1)[1]
    elif "clipboard" in text_lower:
        action = "summarize_clipboard"
    elif "dark mode" in text_lower:
        action = "dark_mode"
    elif "light mode" in text_lower:
        action = "light_mode"
    elif "panic" in text_lower or "hide everything" in text_lower:
        action = "panic"
    elif text_lower.startswith("remember that ") or text_lower.startswith("jarvis remember that "):
        action = "remember"
        action_parts = text.split("remember that ")
        if len(action_parts) > 1:
            parameters["fact"] = action_parts[1]
    elif text_lower.startswith("play "):
        action = "play_song"
        parameters["song"] = text.replace("play ", "").strip()
    elif "timer" in text_lower:
        action = "set_timer"
        match = re.search(r'(\d+)\s*(second|minute|hour)', text_lower)
        if match:
            parameters["amount"] = int(match.group(1))
            parameters["unit"] = match.group(2)
    elif "organize" in text_lower or "snap windows" in text_lower:
        action = "organize_screen"
    elif "shutdown" in text_lower:
        action = "shutdown"
    elif "restart" in text_lower:
        action = "restart"

    return {
        "target": target,
        "action": action,
        "parameters": parameters
    }

def route_command(user_input: str) -> str:
    """
    Routes commands through the centralized command router.
    If the target is local, dispatches directly.
    If remote, uses remote_client if configured.
    """
    config = load_config()
    intent = classify_intent(user_input)
    
    target = intent["target"]
    action = intent["action"]
    params = intent["parameters"]

    logger.info(f"Routed Intent: Target={target}, Action={action}, Params={params}")

    if target == "local":
        # Dispatch to utils modular functions
        if action == "open_chrome":
            return utils.open_chrome()
        elif action == "open_youtube":
            return utils.open_youtube()
        elif action == "open_google":
            return utils.open_google()
        elif action == "open_vscode":
            return utils.open_vscode()
        elif action == "open_downloads":
            return utils.open_downloads()
        elif action == "open_documents":
            return utils.open_documents()
        elif action == "screenshot":
            return utils.take_screenshot()
        elif action == "weather":
            city = params.get("city", "London")
            return utils.get_weather(city)
        elif action == "system_status":
            return utils.get_system_status()
        elif action == "time":
            return utils.get_time()
        elif action == "battery":
            return utils.get_battery()
        elif action == "volume_up":
            return utils.volume_up()
        elif action == "volume_down":
            return utils.volume_down()
        elif action == "mute":
            return utils.mute()
        elif action == "ghost_type":
            return utils.ghost_type(params.get("prompt", ""))
        elif action == "summarize_clipboard":
            return utils.summarize_clipboard()
        elif action == "dark_mode":
            return utils.set_dark_mode()
        elif action == "light_mode":
            return utils.set_light_mode()
        elif action == "panic":
            return utils.panic_button()
        elif action == "remember":
            return utils.remember_fact(params.get("fact", ""))
        elif action == "play_song":
            return utils.play_song(params.get("song", ""))
        elif action == "set_timer":
            return utils.set_timer(params.get("amount", 10), params.get("unit", "second"))
        elif action == "organize_screen":
            return utils.organize_screen()
        elif action == "shutdown":
            return utils.confirm_shutdown()
        elif action == "restart":
            return utils.restart_system()
        else:
            # Fall back to checking legacy handle_command just in case of unmatched pattern
            legacy_res = utils.handle_command(user_input)
            if legacy_res:
                return legacy_res
            return ""

    else:
        # Remote target (e.g. Linux)
        if not config.get("remote_enabled", False):
            return f"Remote commands are currently disabled. Tried targeting '{target}' for action '{action}'."
        
        if not remote_client.is_linux_online():
            return "Linux agent is currently offline."

        # Send action payload via client stub
        payload = {
            "target": target,
            "action": action,
            "parameters": params
        }
        res = remote_client.send_remote_action(payload)
        return res.get("message", "Dispatched to remote device.")
