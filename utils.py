import webbrowser
import os
import datetime
import subprocess
import urllib.request
import xml.etree.ElementTree as ET
import urllib.parse
import json
import re

# ─── Modular Action Handlers ───────────────────────────────────────────

def open_youtube() -> str:
    webbrowser.open("https://youtube.com")
    return "Opening YouTube"

def open_google() -> str:
    webbrowser.open("https://google.com")
    return "Opening Google"

def open_chrome() -> str:
    os.system("start chrome")
    return "Opening Chrome"

def open_vscode() -> str:
    os.system("code")
    return "Opening VS Code"

def open_downloads() -> str:
    os.system(f"explorer {os.path.join(os.path.expanduser('~'), 'Downloads')}")
    return "Opening Downloads folder"

def open_documents() -> str:
    os.system(f"explorer {os.path.join(os.path.expanduser('~'), 'Documents')}")
    return "Opening Documents folder"

def get_news(topic: str = "") -> str:
    try:
        if topic:
            safe_topic = urllib.parse.quote(topic)
            url = f"https://news.google.com/rss/search?q={safe_topic}"
        else:
            url = "https://news.google.com/rss"
            
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response:
            xml_data = response.read()
        root = ET.fromstring(xml_data)
        headlines = []
        for item in root.findall('./channel/item')[:3]:
            title = item.find('title').text
            title = title.rsplit(' - ', 1)[0]
            headlines.append(title)
        if headlines:
            if topic:
                return f"Here is the latest news on {topic}. " + ". ".join(headlines)
            else:
                return "Here is the latest news. " + ". ".join(headlines)
        return "I couldn't find any news at the moment."
    except Exception as e:
        return "I am unable to fetch the news right now."

def get_time() -> str:
    now = datetime.datetime.now().strftime("%H:%M")
    return f"The time is {now}"

def get_battery() -> str:
    try:
        result = subprocess.run(
            ["wmic", "path", "Win32_Battery", "get", "EstimatedChargeRemaining"],
            capture_output=True, text=True
        )
        output = result.stdout.strip().split("\n")
        if len(output) > 1:
            percentage = output[1].strip()
            return f"Your battery is at {percentage} percent."
        return "I couldn't read the battery level."
    except:
        return "I couldn't check the battery."

def volume_up() -> str:
    subprocess.run(["powershell", "-Command", "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys([char]175)"])
    return "Increasing volume"

def volume_down() -> str:
    subprocess.run(["powershell", "-Command", "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys([char]174)"])
    return "Decreasing volume"

def mute() -> str:
    subprocess.run(["powershell", "-Command", "$wsh = New-Object -ComObject WScript.Shell; $wsh.SendKeys([char]173)"])
    return "Toggling mute"

def take_screenshot() -> str:
    desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join(desktop_path, f"screenshot_{timestamp}.png")
    
    ps_script = f"""
    Add-Type -AssemblyName System.Windows.Forms
    Add-Type -AssemblyName System.Drawing
    $screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $bitmap = New-Object System.Drawing.Bitmap $screen.Width, $screen.Height
    $graphics = [System.Drawing.Graphics]::FromImage($bitmap)
    $graphics.CopyFromScreen($screen.Location, [System.Drawing.Point]::Empty, $screen.Size)
    $bitmap.Save('{filepath}', [System.Drawing.Imaging.ImageFormat]::Png)
    $graphics.Dispose()
    $bitmap.Dispose()
    """
    try:
        subprocess.run(["powershell", "-Command", ps_script])
        return "Screenshot saved to your desktop."
    except:
        return "I failed to take a screenshot."

def ghost_type(prompt: str) -> str:
    from llm import ask_llm
    generated_text = ask_llm(f"You are a ghost typist. Generate EXACTLY what is asked and NOTHING else. No pleasantries. Prompt: {prompt}")
    
    escaped = generated_text
    for char in ['+', '^', '%', '~', '(', ')', '{', '}', '[', ']']:
        escaped = escaped.replace(char, f"{{{char}}}")
    escaped = escaped.replace("'", "''").replace("\n", "{ENTER}").replace('"', '""')
    
    ps_script = f"""
    Start-Sleep -Seconds 3
    Add-Type -AssemblyName System.Windows.Forms
    [System.Windows.Forms.SendKeys]::SendWait('{escaped}')
    """
    subprocess.Popen(["powershell", "-Command", ps_script])
    return "You have three seconds to click on a text box. Typing it now."

def summarize_clipboard() -> str:
    try:
        result = subprocess.run(["powershell", "-Command", "Get-Clipboard"], capture_output=True, text=True)
        clip_text = result.stdout.strip()
        if not clip_text:
            return "Your clipboard is currently empty."
        
        from llm import ask_llm
        summary = ask_llm(f"Summarize the following text briefly in 1 or 2 sentences: {clip_text}")
        return summary
    except:
        return "I couldn't read your clipboard."

def set_dark_mode() -> str:
    ps_script = """
    Set-ItemProperty -Path HKCU:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize -Name AppsUseLightTheme -Value 0
    Set-ItemProperty -Path HKCU:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize -Name SystemUsesLightTheme -Value 0
    """
    subprocess.run(["powershell", "-Command", ps_script])
    return "Welcome to the dark side."

def set_light_mode() -> str:
    ps_script = """
    Set-ItemProperty -Path HKCU:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize -Name AppsUseLightTheme -Value 1
    Set-ItemProperty -Path HKCU:\\SOFTWARE\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize -Name SystemUsesLightTheme -Value 1
    """
    subprocess.run(["powershell", "-Command", ps_script])
    return "Switching to light mode."

def panic_button() -> str:
    ps_script = """
    $wsh = New-Object -ComObject WScript.Shell
    $wsh.SendKeys([char]173)  # Mute Volume
    (New-Object -ComObject Shell.Application).ToggleDesktop() # Hide all windows
    """
    subprocess.run(["powershell", "-Command", ps_script])
    return "Everything is hidden and muted, sir."

def remember_fact(fact: str) -> str:
    memory_file = os.path.join(os.path.dirname(__file__), "jarvis_memory.txt")
    with open(memory_file, "a") as f:
        f.write(f"- {fact}\n")
    return "I will store that in my long-term memory, sir."

def play_song(song: str) -> str:
    try:
        query = urllib.parse.quote(song)
        html = urllib.request.urlopen("https://www.youtube.com/results?search_query=" + query)
        video_ids = re.findall(r"watch\?v=(\S{11})", html.read().decode())
        if video_ids:
            url = "https://www.youtube.com/watch?v=" + video_ids[0]
            webbrowser.open(url)
            return f"Playing {song} on YouTube."
        else:
            return "I couldn't find that song."
    except:
        return "I failed to connect to YouTube."

def get_weather(city: str) -> str:
    try:
        safe_city = urllib.parse.quote(city)
        req = urllib.request.Request(f"https://wttr.in/{safe_city}?format=j1", headers={'User-Agent': 'Mozilla/5.0'})
        with urllib.request.urlopen(req) as response:
            data = json.loads(response.read().decode())
        temp = data['current_condition'][0]['temp_C']
        desc = data['current_condition'][0]['weatherDesc'][0]['value']
        return f"The current weather in {city} is {desc} at {temp} degrees Celsius."
    except:
        return "I couldn't fetch the weather for that location."

def get_system_status() -> str:
    ps_script = """
    $cpu = (Get-WmiObject Win32_Processor | Measure-Object -Property LoadPercentage -Average).Average
    $ram = Get-WmiObject Win32_OperatingSystem
    $ram_usage = [math]::Round((($ram.TotalVisibleMemorySize - $ram.FreePhysicalMemory) / $ram.TotalVisibleMemorySize) * 100)
    Write-Output "$cpu,$ram_usage"
    """
    result = subprocess.run(["powershell", "-Command", ps_script], capture_output=True, text=True)
    try:
        cpu, ram = result.stdout.strip().split(',')
        return f"CPU usage is at {cpu} percent, and Memory usage is at {ram} percent."
    except:
        return "I failed to run the diagnostic."

def set_timer(num: int, unit: str) -> str:
    seconds = num
    if 'minute' in unit: seconds *= 60
    if 'hour' in unit: seconds *= 3600
    
    ps_script = f"""
    Start-Sleep -Seconds {seconds}
    [System.Console]::Beep(1000, 500)
    [System.Console]::Beep(1000, 500)
    [System.Console]::Beep(1000, 500)
    """
    subprocess.Popen(["powershell", "-Command", ps_script])
    return f"Timer set for {num} {unit}s."

def organize_screen() -> str:
    ps_script = "(New-Object -ComObject Shell.Application).TileVertically()"
    subprocess.run(["powershell", "-Command", ps_script])
    return "I have organized your open windows, sir."

def confirm_shutdown() -> str:
    return "Say confirm shutdown to proceed"

def restart_system() -> str:
    os.system("shutdown /r /t 5")
    return "Restarting in 5 seconds"

# ─── Legacy/Compatibility Interface ───────────────────────────────────

def handle_command(text: str):
    text = text.lower()

    if "open youtube" in text:
        return open_youtube()
    if "open google" in text:
        return open_google()
    if "open chrome" in text:
        return open_chrome()
    if "open vscode" in text:
        return open_vscode()
    if "open downloads" in text:
        return open_downloads()
    if "open documents" in text:
        return open_documents()
        
    if "news" in text or "headlines" in text:
        topic = ""
        if "about " in text:
            topic = text.split("about ")[1]
        elif "related to " in text:
            topic = text.split("related to ")[1]
        elif "on " in text:
            topic = text.split("on ")[1]
        return get_news(topic)

    if "time" in text:
        return get_time()
        
    if "battery" in text or "charge" in text:
        return get_battery()

    if "volume up" in text:
        return volume_up()
    if "volume down" in text:
        return volume_down()
    if "mute" in text:
        return mute()

    if "screenshot" in text or "capture screen" in text:
        return take_screenshot()

    if text.startswith("type ") or text.startswith("write "):
        prompt = text.split(" ", 1)[1]
        return ghost_type(prompt)

    if "clipboard" in text:
        return summarize_clipboard()

    if "dark mode" in text:
        return set_dark_mode()
    if "light mode" in text:
        return set_light_mode()

    if "hide everything" in text or "panic" in text:
        return panic_button()

    if text.startswith("remember that ") or text.startswith("jarvis remember that "):
        fact = text.split("remember that ")[1]
        return remember_fact(fact)

    if text.startswith("play "):
        song = text.replace("play ", "").strip()
        return play_song(song)

    if "weather in " in text:
        city = text.split("weather in ")[1].strip()
        return get_weather(city)

    if "diagnostic" in text or "system status" in text:
        return get_system_status()

    if "set a timer for " in text:
        match = re.search(r'(\d+)\s*(second|minute|hour)', text)
        if match:
            num = int(match.group(1))
            unit = match.group(2)
            return set_timer(num, unit)

    if "organize my screen" in text or "snap windows" in text:
        return organize_screen()

    if "shutdown" in text:
        return confirm_shutdown()
    if "restart" in text:
        return restart_system()

    return None