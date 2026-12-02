import multiprocessing
import threading

from ai import ai_init
from api import run_server
from core import Session
from stt import stt_init
from tts import speak, tts_init
from vision import recognizer_thread


def main():
    camera_ready = multiprocessing.Event()
    frame_queue = multiprocessing.Queue(maxsize=2)

    tts_init()

    session = Session()
    stt_handler = stt_init(session.on_final, session.on_partial)
    threading.Thread(target=stt_handler.get_text, daemon=True).start()

    # Start the camera process only after the CPU-heavy STT model load is
    # done. Importing vision.py pulls in DeepFace (a slow TF/Keras backend
    # load) right as the process starts, and running that at the same time
    # as the STT model load pushes this Pi into under-voltage throttling,
    # roughly tripling STT's load time.
    camera_process = multiprocessing.Process(
        target=recognizer_thread,
        args=(camera_ready, frame_queue),
        daemon=True,
    )
    camera_process.start()

    def announce_camera():
        if camera_ready.wait(timeout=30):
            speak('camera online')
        else:
            print('camera not available, continuing without it')

    # Don't make the server wait on the camera: the API doesn't need it,
    # frames just won't appear in the stream until it's ready.
    threading.Thread(target=announce_camera, daemon=True).start()

    # Warm the AI handshake now (after STT) so it's cached before the first
    # /api/start, instead of making the first "Start" click in the GUI
    # wait on it.
    threading.Thread(target=ai_init, daemon=True).start()

    run_server(session, frame_queue, host="0.0.0.0", port=8000)


if __name__ == "__main__":
    main()
