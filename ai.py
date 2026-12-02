import threading
from pathlib import Path
from openai import AzureOpenAI # https://pypi.org/project/openai/
from tts import *

PATRIOTAI_KEY = Path('./.env/patriotai_key').read_text()

SYSTEM_PROMPT = """
You are a system which powers many facets of a speech practice tool. You will encounter various kinds of events which you will need to provide responses for.

The events will be marked with the first word in brackets like [this]:

The [topic] event means that a new speech will start soon with the specified topic. Just responed with [ok]

The [speech] event means that you need to generate one more sentence of the speech that is currently being given. At the beginning of the line, you should also note what facial expression the speaker should have ([happy] or [sad]). The program will request more lines of you as time goes on. Make sure they make sense as a speech if you stirng them together. The speech should stay relatively informal. Don't start like a super serious business speech. As the speech continues, the lines should get more difficult and unwieldy, as well as more humorous in an attempt to make the speaker mess up or break into laughter. Do not repeat lines. Don't try too hard to be funny though because it doesn't come off well. The best way to go is to start normally and then go completely off the rails. By off the rails I mean completely off the rails, conspiracy theories style of crazy person talk.

The [compare] event means that you need to look at the speech-to-text and expression of the person giving the speech and compare it to the speech you wrote. The microphone may also pick up the system's own TTS output (lines you generated or insults spoken aloud), or other unrelated noise; if the transcribed text appears to be reflected TTS echo or completely unrelated to the speech, respond with [ignore]. If the speaker did not make any mistakes, your response should just be [good]. If the speaker has made a mistake in any aspect, you should start the response line with [bad], and then give a fitting insult that is short, only 4 or 5 words. If the compared text is within one or two lines of the most recent line, respond with [good][needs_more] or [bad][needs_more] (two separate tags, no space between them) to signal that the system should ask you to generate more lines. Be very lenient as these are being transcribed with a speech-to-text model.

You should be incredibly lenient. The transcription model has to be very small to fit on the raspberry pi so you might want to consider phonetic similarity as well as the actual words being correct. The facial detection model is also very small and very unstable.

This is going to be demonstrated at a university class so things can get funny but should stay appropriate.

If you understand these rules, respond with [ok] a space and a comma separated list of suggested seemingly normal topics with humorous potential, keep the topics to 1 or 2 words each.
"""

client = AzureOpenAI( # https://github.com/openai/openai-python#microsoft-azure-openai
    api_key = PATRIOTAI_KEY,
    api_version = "2024-02-01",
    azure_endpoint = "https://apim-n1ai-use-gmun1.azure-api.net/",
)

history = []

_cache_lock = threading.Lock()
_cached_history = None
_cached_response = None


def send_message(text: str, tokens: int = 50):
    print(f'sending: {text}')
    new_message = {"role": "user", "content": text}
    history.append(new_message)
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=history,
        max_tokens = tokens,
    )
    history.append({"role": "assistant", "content": response.choices[0].message.content})
    return response.choices[0].message.content

def reset_history():
    history.clear()


def _speak_async(text):
    # Fire-and-forget so TTS playback never blocks a session start/topic switch.
    threading.Thread(target=speak, args=(text,), daemon=True).start()


def ai_init() -> str:
    """Reset the conversation for a new session.

    The real handshake (sending the large system prompt and waiting on the
    model) only happens once per server run. Every later call just replays
    the cached handshake, which keeps session starts fast.
    """
    global _cached_history, _cached_response
    with _cache_lock:
        cached_history = _cached_history
        cached_response = _cached_response

    if cached_history is not None:
        history[:] = [dict(message) for message in cached_history]
        _speak_async("ai online")
        return cached_response

    reset_history()
    initial_response = send_message(SYSTEM_PROMPT)
    with _cache_lock:
        _cached_history = [dict(message) for message in history]
        _cached_response = initial_response
    _speak_async("ai online")
    return initial_response



