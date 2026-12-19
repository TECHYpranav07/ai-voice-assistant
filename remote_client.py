import json
import logging
import requests
import threading
import time
import os

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("RemoteClient")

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
        "remote_enabled": False,
        "remote_timeout": 5
    }

# Global connection state cache
_is_online = False
_status_details = {
    "connected": False,
    "status": "disconnected"
}
_monitor_thread = None

def is_linux_online() -> bool:
    """
    Returns the cached online status of the Linux Agent.
    """
    return _is_online

def get_linux_status() -> dict:
    """
    Returns the cached status details of the Linux Agent.
    """
    return _status_details

def ping_remote_host() -> bool:
    """
    Pings the Linux agent using requests.
    GET / expecting: {"status": "online"}
    """
    config = load_config()
    if not config.get("remote_enabled", False):
        return False
        
    host = config.get("linux_host", "").strip()
    port = config.get("linux_port", 8000)
    timeout = config.get("remote_timeout", 5)
    
    if not host:
        return False
        
    url = f"http://{host}:{port}/"
    try:
        response = requests.get(url, timeout=timeout)
        if response.status_code == 200:
            data = response.json()
            if data.get("status") == "online":
                return True
    except Exception as e:
        logger.debug(f"Ping failed to {url}: {e}")
    return False

def get_remote_status() -> dict:
    """
    Directly queries the remote system diagnostics.
    """
    config = load_config()
    host = config.get("linux_host", "").strip()
    
    if not host or not is_linux_online():
        return {
            "connected": False,
            "host": host,
            "status": "disconnected"
        }
        
    return {
        "connected": True,
        "host": host,
        "status": "online"
    }

def send_remote_action(action: dict) -> dict:
    """
    Dispatches a RemoteAction payload to the Linux Agent via POST /execute.
    Payload format:
    {
        "action": action["action"],
        "parameters": action.get("parameters", {})
    }
    """
    config = load_config()
    host = config.get("linux_host", "").strip()
    port = config.get("linux_port", 8000)
    timeout = config.get("remote_timeout", 5)
    
    target = action.get("target")
    action_name = action.get("action")
    parameters = action.get("parameters", {})
    
    # Requirement 7: Keep existing logging
    logger.info("Preparing remote dispatch via POST /execute...")
    logger.info(f"Target: {target}")
    logger.info(f"Action: {action_name}")
    logger.info(f"Parameters: {json.dumps(parameters)}")

    if not is_linux_online():
        return {
            "status": "failed",
            "message": "Linux agent is currently offline."
        }

    url = f"http://{host}:{port}/execute"
    payload = {
        "action": action_name,
        "parameters": parameters
    }
    
    try:
        response = requests.post(url, json=payload, timeout=timeout)
        if response.status_code == 200:
            return response.json()
        else:
            return {
                "status": "failed",
                "message": f"Agent responded with status code {response.status_code}"
            }
    except Exception as e:
        logger.error(f"Error dispatching remote action to {url}: {e}")
        return {
            "status": "failed",
            "message": "Error communicating with Linux Agent."
        }

# ─── Connectivity Monitor Thread ──────────────────────────────────────

class ConnectivityMonitor(threading.Thread):
    def run(self):
        global _is_online, _status_details
        time.sleep(2)
        while True:
            try:
                online = ping_remote_host()
                if online:
                    if not _is_online:
                        logger.info("[REMOTE] Linux Agent ONLINE")
                    _is_online = True
                    _status_details = {
                        "connected": True,
                        "status": "online"
                    }
                else:
                    if _is_online:
                        logger.warning("[REMOTE] Linux Agent OFFLINE")
                    _is_online = False
                    _status_details = {
                        "connected": False,
                        "status": "offline"
                    }
            except Exception as e:
                logger.error(f"Connectivity Monitor Error: {e}")
            time.sleep(30)

def start_monitor():
    global _monitor_thread
    if _monitor_thread is None:
        _monitor_thread = ConnectivityMonitor(daemon=True)
        _monitor_thread.start()

# Start the background thread on import
start_monitor()
