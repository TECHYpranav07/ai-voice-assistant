import speech_recognition as sr

recognizer = sr.Recognizer()

def listen_for_wake_word():
    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)
        audio = recognizer.listen(source)

    try:
        text = recognizer.recognize_google(audio).lower()
        print(f"Heard during wake word: {text}")

        if "hello" in text:
            print("Wake word detected")
            return True
    except Exception as e:
        print(f"Wake word error: {e}")
        pass

    return False