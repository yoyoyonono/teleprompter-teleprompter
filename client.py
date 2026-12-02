#!/usr/bin/env python3
import argparse
import queue
import threading
import time

from tcp_client import TeleprompterClient


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    events = queue.Queue()
    disconnected = threading.Event()

    def on_event(message):
        events.put(message)
        if message.get("type") == "rejected":
            disconnected.set()

    def on_frame(_jpeg):
        pass  # this CLI client doesn't render video

    client = TeleprompterClient(args.host, args.port, on_event, on_frame)

    while True:
        try:
            client.connect(timeout=3)
            break
        except OSError:
            print("waiting for server...")
            time.sleep(1)

    def read_loop():
        client.read_loop()
        disconnected.set()

    threading.Thread(target=read_loop, daemon=True).start()

    def printer():
        while True:
            message = events.get()
            event_type = message.get("type")
            data = message.get("data", {})
            if event_type == "speech":
                print(f"new speech: {data.get('raw', data.get('text', ''))}")
            elif event_type == "transcript" and data.get("final"):
                print(f"Transcribed: {data.get('text', '')}")
            elif event_type == "feedback":
                verdict = data.get("verdict")
                if verdict == "bad":
                    print(f"[bad] {data.get('insult', '')}")
                else:
                    print(f"[{verdict}] {data.get('transcript', '')}")
            elif event_type == "error":
                print(f"[error] {data.get('message', '')}")
            elif event_type == "rejected":
                print(f"[rejected] {data.get('reason', '')}")

    threading.Thread(target=printer, daemon=True).start()

    try:
        client.send_command("stop")
    except Exception:
        pass

    try:
        response = client.send_command("start", timeout=120)
    except Exception as e:
        print(f"start failed: {e}")
        return

    topics = response.get("topics", [])
    for i, topic in enumerate(topics):
        print(f"{i + 1}. {topic}")

    choice = input("Choose a topic: ").strip()
    try:
        topic = topics[int(choice) - 1]
    except (ValueError, IndexError):
        topic = choice

    try:
        client.send_command("topic", topic=topic, timeout=120)
    except Exception as e:
        print(f"topic failed: {e}")
        return

    print("listening... Ctrl+C to stop")
    try:
        while not disconnected.is_set():
            time.sleep(0.5)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            client.send_command("stop")
        except Exception:
            pass
        client.close()


if __name__ == "__main__":
    main()
