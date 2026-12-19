import os

# Your Groq API Key (set GROQ_API_KEY in environment)
API_KEY = os.getenv("GROQ_API_KEY", "")

# Groq is insanely fast because it runs on LPUs instead of GPUs.
# We will use the massive 70-billion parameter Llama 3.3 model!
MODELS = [
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "mixtral-8x7b-32768",
    "gemma2-9b-it"
]

# Maintain conversational memory
messages = [
    {"role": "system", "content": "You are J.A.R.V.I.S., a highly advanced AI assistant. You must be concise, conversational, and helpful. Do not use formatting like asterisks or bold text since your response will be spoken out loud."}
]

import httpx
import os

def ask_llm(prompt):
    global messages
    
    # Dynamically inject long-term memory into the system prompt
    memory_file = os.path.join(os.path.dirname(__file__), "jarvis_memory.txt")
    memory_content = ""
    if os.path.exists(memory_file):
        with open(memory_file, "r") as f:
            memory_content = f.read().strip()
            
    system_prompt = "You are J.A.R.V.I.S., a highly advanced AI assistant. You must be concise, conversational, and helpful. Do not use formatting like asterisks or bold text since your response will be spoken out loud."
    if memory_content:
        system_prompt += f"\n\nHere are some important long-term memories and facts about the user:\n{memory_content}"
        
    messages[0]["content"] = system_prompt
    
    # Add the user prompt to memory
    messages.append({"role": "user", "content": prompt})
    
    # Using the lightning-fast Groq endpoint
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json"
    }
    
    for model in MODELS:
        data = {
            "model": model,
            "messages": messages
        }
        
        try:
            response = httpx.post(url, headers=headers, json=data, timeout=10.0)
            
            if response.status_code == 200:
                result = response.json()
                ai_reply = result['choices'][0]['message']['content']
                
                # Add the AI's reply to memory
                messages.append({"role": "assistant", "content": ai_reply})
                
                return ai_reply.strip()
                
            elif response.status_code == 429:
                print(f"[{model}] is rate-limited on Groq. Trying fallback...")
                continue
            else:
                print(f"[{model}] failed with {response.status_code}. Trying fallback...")
                continue
                
        except Exception as e:
            print(f"[{model}] connection error: {e}. Trying fallback...")
            continue

    return "All of my Groq processors are currently busy or rate-limited."