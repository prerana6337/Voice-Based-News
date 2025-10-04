import speech_recognition as sr
import pyttsx3
import requests
import json
from config import NEWS_API_KEY, VOICE_RATE, VOICE_VOLUME, NEWS_CATEGORIES, DEFAULT_CATEGORY, DEFAULT_COUNTRY, MAX_HEADLINES, FEEDBACK_PROMPT
import time
from datetime import datetime

# Initialize recognizer and TTS engine
recognizer = sr.Recognizer()
recognizer.energy_threshold = 4000  # Adjust sensitivity
tts_engine = pyttsx3.init()

# Set voice properties
tts_engine.setProperty('rate', VOICE_RATE)
tts_engine.setProperty('volume', VOICE_VOLUME)

# Get available voices
voices = tts_engine.getProperty('voices')
# Set default voice (first available voice)
tts_engine.setProperty('voice', voices[0].id)

def set_voice(preferred_voice='male'):
    """Set the voice based on preference (male/female)"""
    for voice in voices:
        if preferred_voice.lower() == 'female' and 'female' in voice.name.lower():
            tts_engine.setProperty('voice', voice.id)
            return True
        elif preferred_voice.lower() == 'male' and 'male' in voice.name.lower():
            tts_engine.setProperty('voice', voice.id)
            return True
    return False

def speak(text, rate=None, volume=None):
    """
    Speak the given text with optional rate and volume adjustments
    :param text: Text to speak
    :param rate: Optional speech rate (words per minute)
    :param volume: Optional volume (0.0 to 1.0)
    """
    if rate:
        tts_engine.setProperty('rate', rate)
    if volume:
        tts_engine.setProperty('volume', volume)
    
    print(f"Speaking: {text}")
    tts_engine.say(text)
    tts_engine.runAndWait()
    
    # Reset to default values
    if rate:
        tts_engine.setProperty('rate', VOICE_RATE)
    if volume:
        tts_engine.setProperty('volume', VOICE_VOLUME)

def get_news_headlines(category='general', country=DEFAULT_COUNTRY):
    """
    Fetch news headlines from NewsAPI
    :param category: News category
    :param country: Country code
    :return: List of headlines
    """
    try:
        if category not in NEWS_CATEGORIES.values():
            category = DEFAULT_CATEGORY
        
        api_url = f'https://newsapi.org/v2/top-headlines?country={country}&category={category}&apiKey={NEWS_API_KEY}'
        response = requests.get(api_url)
        
        if response.status_code != 200:
            raise Exception(f"API Error: {response.status_code}")
            
        data = response.json()
        if data['status'] != 'ok':
            raise Exception(f"API Error: {data['status']}")
            
        headlines = []
        for article in data['articles'][:MAX_HEADLINES]:
            headline = article.get('title', 'No title available')
            # Add source name to headline
            source = article.get('source', {}).get('name', '')
            if source:
                headline += f" (from {source})"
            headlines.append(headline)
            
        return headlines
        
    except Exception as e:
        print(f"Error fetching news: {str(e)}")
        return []

def listen_command(timeout=5):
    """
    Listen for user command with timeout
    :param timeout: Maximum time to wait for input
    :return: User's command or None if no input
    """
    try:
        with sr.Microphone() as source:
            print("Listening for your command...")
            recognizer.adjust_for_ambient_noise(source)
            audio = recognizer.listen(source, timeout=timeout)
            
            command = recognizer.recognize_google(audio)
            print(f"You said: {command}")
            return command.lower()
            
    except sr.UnknownValueError:
        print("Sorry, I didn't catch that. Please try again.")
    except sr.RequestError:
        print("Sorry, my speech service is down. Please try again later.")
    except sr.WaitTimeoutError:
        print("No input detected. Please try again.")
    
    return None

def infer_category(command):
    """
    Infer news category from user command
    :param command: User's voice command
    :return: News category
    """
    command = command.lower()
    for category in NEWS_CATEGORIES.values():
        if category in command:
            return category
    return DEFAULT_CATEGORY

def main():
    speak("Welcome to Voice News Interface!")
    speak("You can ask for news by category or say 'exit' to quit.")
    
    while True:
        command = listen_command()
        if not command:
            continue
            
        if 'exit' in command or 'quit' in command:
            speak("Goodbye!")
            break
            
        # Handle voice preferences
        if 'voice' in command:
            if 'female' in command:
                set_voice('female')
                speak("Switching to female voice.")
            elif 'male' in command:
                set_voice('male')
                speak("Switching to male voice.")
            continue
            
        # Handle speed preferences
        if 'faster' in command:
            tts_engine.setProperty('rate', tts_engine.getProperty('rate') + 50)
            speak("Speaking faster.")
            continue
        elif 'slower' in command:
            tts_engine.setProperty('rate', tts_engine.getProperty('rate') - 50)
            speak("Speaking slower.")
            continue
            
        category = infer_category(command)
        headlines = get_news_headlines(category)
        
        if headlines:
            reply = f"Here are today's top {category} headlines."
            speak(reply)
            
            for i, headline in enumerate(headlines, 1):
                print(f"{i}. {headline}")
                speak(f"{i}. {headline}")
            
            # Ask for feedback
            speak(FEEDBACK_PROMPT)
            feedback = listen_command(timeout=3)
            if feedback and 'yes' in feedback.lower():
                speak("Fetching more news...")
                # Fetch next set of headlines
                headlines = get_news_headlines(category)
                if headlines:
                    for headline in headlines:
                        print(headline)
                        speak(headline)
        else:
            speak("Sorry, I couldn't find any news at the moment.")
            speak("Please try a different category or check your internet connection.")

if __name__ == "__main__":
    main()
