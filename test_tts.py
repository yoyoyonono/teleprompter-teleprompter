#!/usr/bin/env python3
from tts import tts_init, speak

if __name__ == "__main__":
    tts_init()
    speak("This is a Piper text to speech test.")
    print("done")
