#!/usr/bin/env python3
"""Basic Tk GUI client for the teleprompter API."""

import argparse
import collections
import os
import queue
import random
import sys
import threading
import time
import tkinter as tk
from tkinter import ttk

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from tcp_client import TeleprompterClient  # noqa: E402


MAX_PREVIEW_WIDTH = 320
PREVIEW_INTERVAL_MS = 10
GUI_STATS = bool(os.environ.get("GUI_STATS"))


class TeleprompterGui:
    def __init__(self, root, host, port):
        self.root = root
        self.root.title("Teleprompter GUI Client")
        self.root.geometry("1200x850")
        self.root.protocol("WM_DELETE_WINDOW", self.close)

        self.host = host
        self.port = port

        self.running = True
        self.busy = False
        self.flow_id = 0
        self.stop_event = threading.Event()
        self.client = None
        self.cv2 = None
        self.np = None
        self.photo = None
        self.preview_ring = collections.deque(maxlen=4)
        self.preview_logged = False
        self.initialized = False
        self.stats_rendered = 0
        self.stats_received = 0
        self.stats_start = time.time()
        self.stats_photo = 0.0
        self.stats_config = 0.0
        self.current_state = "disconnected"
        self.current_topic = ""
        self.seen_lines = 0
        self.last_conn_error = None

        self.events = queue.Queue()
        self.previews = queue.Queue(maxsize=2)

        self.state_var = tk.StringVar(value="state: disconnected")
        self.server_var = tk.StringVar(value=f"server: {host}:{port}")
        self.topic_var = tk.StringVar()
        self.emotion_var = tk.StringVar(value="emotion: -")
        self.partial_var = tk.StringVar(value="")

        self.build()
        self.root.bind("<F5>", lambda e: self.start_session())
        self.root.bind("<F6>", lambda e: self.new_topic())
        self.root.bind("<F7>", lambda e: self.stop_session())
        self.root.bind("<Control-q>", lambda e: self.close())

        self.root.after(50, self.pump_events)
        self.root.after(PREVIEW_INTERVAL_MS, self.pump_preview)

        self.conn_thread = threading.Thread(target=self.connection_loop, daemon=True)
        self.conn_thread.start()
        self.threads = [self.conn_thread]

    # ---------- layout ----------

    def build(self):
        top = ttk.Frame(self.root, padding=(8, 6))
        top.pack(fill="x")

        self.start_button = ttk.Button(top, text="Start (F5)", command=self.start_session)
        self.start_button.pack(side="left")
        self.new_topic_button = ttk.Button(top, text="New Topic (F6)", command=self.new_topic)
        self.new_topic_button.pack(side="left", padx=6)
        ttk.Button(top, text="Stop (F7)", command=self.stop_session).pack(side="left")
        ttk.Label(top, textvariable=self.state_var, font=("Sans", 11, "bold")).pack(side="left", padx=16)
        ttk.Label(top, textvariable=self.server_var, foreground="#666").pack(side="right")

        main = ttk.Frame(self.root, padding=(8, 0, 8, 8))
        main.pack(fill="both", expand=True)
        main.columnconfigure(0, weight=0)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        left = ttk.Frame(main)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 8))

        right = ttk.Frame(main)
        right.grid(row=0, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=3)
        right.rowconfigure(1, weight=2)

        topics_box = ttk.LabelFrame(left, text="Topics", padding=6)
        topics_box.pack(fill="both", expand=True)

        list_frame = ttk.Frame(topics_box)
        list_frame.pack(fill="both", expand=True)
        self.topics_list = tk.Listbox(list_frame, height=9, exportselection=False)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=self.topics_list.yview)
        self.topics_list.configure(yscrollcommand=scrollbar.set)
        self.topics_list.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.topics_list.bind("<Double-Button-1>", lambda e: self.new_topic())

        entry_row = ttk.Frame(topics_box)
        entry_row.pack(fill="x", pady=(6, 0))
        ttk.Label(entry_row, text="Custom topic:").pack(side="left")
        topic_entry = ttk.Entry(entry_row, textvariable=self.topic_var)
        topic_entry.pack(side="left", fill="x", expand=True, padx=6)
        topic_entry.bind("<Return>", lambda e: self.start_session())
        ttk.Label(entry_row, text="Enter = start", foreground="#666").pack(side="left")
        ttk.Label(
            topics_box,
            text="Start = typed/random  ·  New Topic = selected  ·  double-click works",
            foreground="#666",
        ).pack(anchor="w", pady=(4, 0))

        camera_box = ttk.LabelFrame(left, text="Camera", padding=6)
        camera_box.pack(fill="x", pady=(8, 0))
        self.camera_label = ttk.Label(camera_box, text="camera stream", anchor="center")
        self.camera_label.pack(fill="x")
        ttk.Label(camera_box, textvariable=self.emotion_var).pack(anchor="w", pady=(6, 0))
        ttk.Label(
            camera_box,
            textvariable=self.partial_var,
            foreground="#666",
            wraplength=MAX_PREVIEW_WIDTH,
        ).pack(anchor="w")

        script_box = ttk.LabelFrame(right, text="Teleprompter", padding=6)
        script_box.grid(row=0, column=0, sticky="nsew")
        self.script_text = tk.Text(
            script_box,
            wrap="word",
            font=("Sans", 16),
            height=14,
            state="disabled",
            padx=8,
            pady=8,
        )
        script_scroll = ttk.Scrollbar(script_box, orient="vertical", command=self.script_text.yview)
        self.script_text.configure(yscrollcommand=script_scroll.set)
        self.script_text.pack(side="left", fill="both", expand=True)
        script_scroll.pack(side="right", fill="y")

        log_box = ttk.LabelFrame(right, text="Transcript / Feedback", padding=6)
        log_box.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        self.log_text = tk.Text(
            log_box,
            wrap="word",
            font=("Monospace", 10),
            height=10,
            state="disabled",
        )
        log_scroll = ttk.Scrollbar(log_box, orient="vertical", command=self.log_text.yview)
        self.log_text.configure(yscrollcommand=log_scroll.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll.pack(side="right", fill="y")

    # ---------- server calls ----------

    def start_session(self):
        self.start_flow(self.topic_var.get().strip() or None)

    def new_topic(self):
        topic = self.topic_var.get().strip()
        if not topic:
            selection = self.topics_list.curselection()
            if selection:
                topic = self.topics_list.get(selection[0])
        self.start_flow(topic or None)

    def start_flow(self, topic):
        if self.busy:
            self.log("already starting, hold on")
            return
        # Called on the Tk main thread, so it's safe to touch widgets directly
        # here. This gives instant feedback instead of waiting on the network.
        self.set_busy(True)
        self.update_state_label(state="starting...")
        self.log("starting...")
        self.flow_id += 1
        flow = self.flow_id

        def work():
            try:
                self.send(cmd="stop")
                if flow != self.flow_id:
                    return
                response = self.send(cmd="start", timeout=180)
                if flow != self.flow_id:
                    self.send(cmd="stop")
                    return
                topics = response.get("topics", [])
                chosen = topic or (random.choice(topics) if topics else "")
                if not chosen:
                    raise RuntimeError("server returned no topics")
                self.events.put(("topics", (topics, chosen)))
                self.events.put(("log", f"starting topic: {chosen}"))
                self.send(cmd="topic", timeout=180, topic=chosen)
                if flow != self.flow_id:
                    self.send(cmd="stop")
                    return
                self.events.put(("log", f"topic started: {chosen}"))
            except Exception as exc:
                self.events.put(("log", f"start failed: {exc}"))
                try:
                    self.send(cmd="stop")
                except Exception:
                    pass
            finally:
                if flow == self.flow_id:
                    self.events.put(("busy", False))

        threading.Thread(target=work, daemon=True).start()

    def set_busy(self, busy):
        self.busy = busy
        state = "disabled" if busy else "normal"
        self.start_button.configure(state=state)
        self.new_topic_button.configure(state=state)

    def stop_session(self):
        self.flow_id += 1
        self.set_busy(False)
        self.log("stopping session...")

        def work():
            try:
                self.send(cmd="stop")
                self.events.put(("log", "session stopped"))
            except Exception as exc:
                self.events.put(("log", f"stop failed: {exc}"))

        threading.Thread(target=work, daemon=True).start()

    def send(self, cmd, timeout=15, **fields):
        client = self.client
        if client is None:
            raise ConnectionError("not connected to server")
        return client.send_command(cmd, timeout=timeout, **fields)

    # ---------- raw TCP connection ----------

    def connection_loop(self):
        try:
            import cv2
            import numpy as np
            self.cv2 = cv2
            self.np = np
        except Exception as exc:
            self.events.put(("log", f"camera unavailable: {exc}"))

        while self.running:
            client = TeleprompterClient(self.host, self.port, self.on_event, self.on_frame)
            try:
                client.connect(timeout=5)
            except OSError as exc:
                text = str(exc)
                if self.running and text != self.last_conn_error:
                    self.last_conn_error = text
                    self.events.put(("log", f"connect failed: {text}"))
                self.events.put(("offline", None))
                self.stop_event.wait(2)
                continue

            self.last_conn_error = None
            self.client = client
            self.events.put(("log", "connected"))
            try:
                client.read_loop()
            except Exception as exc:
                self.events.put(("log", f"connection error: {exc}"))
            finally:
                self.client = None
                client.close()
                if self.running:
                    self.events.put(("log", "disconnected"))
                    self.events.put(("offline", None))
            self.stop_event.wait(1)

    def on_event(self, message):
        """Runs on the connection thread; just hand off to the Tk thread."""
        event_type = message.get("type")
        if event_type == "state":
            self.events.put(("state", message.get("data", {})))
        elif event_type == "rejected":
            reason = message.get("data", {}).get("reason", "connection rejected")
            self.events.put(("log", f"server: {reason}"))
        else:
            self.events.put(("ws", message))

    def on_frame(self, jpeg):
        """Runs on the connection thread; just hand off to the Tk thread."""
        if self.cv2 is None or self.np is None:
            return
        self.publish_preview(jpeg, self.cv2, self.np)

    def on_ws_event(self, event):
        event_type = event.get("type")
        data = event.get("data", {})

        if event_type == "speech":
            self.add_line(data)
        elif event_type == "transcript":
            if data.get("final"):
                if self.partial_var.get():
                    self.partial_var.set("")
                self.add_transcript(data.get("text", ""))
            else:
                text = f"you: {data.get('text', '')}"
                if text != self.partial_var.get():
                    self.partial_var.set(text)
        elif event_type == "feedback":
            self.add_feedback(data)
        elif event_type == "emotion":
            text = f"emotion: {data.get('emotion') or '-'}"
            if text != self.emotion_var.get():
                self.emotion_var.set(text)
        elif event_type == "status":
            self.update_state_label(state=data.get("state"), topic=data.get("topic"))
        elif event_type == "error":
            self.log(f"[server error] {data.get('message', '')}")

    # ---------- camera ----------

    def publish_preview(self, jpeg, cv2, np):
        image = cv2.imdecode(np.frombuffer(jpeg, dtype=np.uint8), cv2.IMREAD_COLOR)
        if image is None:
            return
        height, width = image.shape[:2]
        if width > MAX_PREVIEW_WIDTH:
            scale = MAX_PREVIEW_WIDTH / width
            image = cv2.resize(
                image,
                (MAX_PREVIEW_WIDTH, int(height * scale)),
                interpolation=cv2.INTER_LINEAR,
            )
        rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        height, width = rgb.shape[:2]
        ppm = f"P6\n{width} {height}\n255\n".encode() + rgb.tobytes()
        try:
            self.previews.put_nowait(ppm)
        except queue.Full:
            try:
                self.previews.get_nowait()
            except queue.Empty:
                pass
            try:
                self.previews.put_nowait(ppm)
            except queue.Full:
                pass
        self.stats_received += 1

    # ---------- display ----------

    def pump_events(self):
        for _ in range(300):
            try:
                kind, data = self.events.get_nowait()
            except queue.Empty:
                break
            if kind == "ws":
                self.on_ws_event(data)
            elif kind == "state":
                self.on_state(data)
            elif kind == "topics":
                topics, chosen = data
                self.clear_script()
                self.partial_var.set("")
                self.set_topics(topics, chosen)
                self.current_topic = chosen
                self.update_state_label()
            elif kind == "log":
                self.log(data)
            elif kind == "offline":
                self.update_state_label(state="server unreachable", topic="")
            elif kind == "busy":
                self.set_busy(data)
        self.root.after(50, self.pump_events)

    def pump_preview(self):
        ppm = None
        while True:
            try:
                ppm = self.previews.get_nowait()
            except queue.Empty:
                break
        if ppm is not None:
            t0 = time.perf_counter()
            self.photo = tk.PhotoImage(data=ppm)
            self.preview_ring.append(self.photo)
            t1 = time.perf_counter()
            self.camera_label.configure(image=self.photo, text="")
            t2 = time.perf_counter()
            self.stats_rendered += 1
            self.stats_photo += t1 - t0
            self.stats_config += t2 - t1
            if not self.preview_logged:
                self.preview_logged = True
                self.log(
                    f"camera preview ready ({self.photo.width()}x{self.photo.height()})"
                )
        if GUI_STATS:
            now = time.time()
            if now - self.stats_start >= 5.0:
                n = max(self.stats_rendered, 1)
                print(
                    f"gui: in {self.stats_received / (now - self.stats_start):.1f} fps, "
                    f"render {self.stats_rendered / (now - self.stats_start):.1f} fps, "
                    f"photo {self.stats_photo / n * 1000:.1f} ms, "
                    f"config {self.stats_config / n * 1000:.1f} ms",
                    flush=True,
                )
                self.stats_start = now
                self.stats_rendered = 0
                self.stats_received = 0
                self.stats_photo = 0.0
                self.stats_config = 0.0
        self.root.after(PREVIEW_INTERVAL_MS, self.pump_preview)

    def on_state(self, state):
        if not self.initialized:
            self.initialized = True
            self.clear_script()
            self.log_text.configure(state="normal")
            self.log_text.delete("1.0", "end")
            self.log_text.configure(state="disabled")
            self.seen_lines = 0
            for line in state.get("lines", []):
                self.add_line(line)
            for text in state.get("transcripts", []):
                self.add_transcript(text)
            for feedback in state.get("feedback", []):
                self.add_feedback(feedback)
            if state.get("emotion"):
                self.emotion_var.set(f"emotion: {state['emotion']}")
            if state.get("topics"):
                self.set_topics(state["topics"])
            self.log("state loaded from server")

        self.update_state_label(
            state=state.get("state"), topic=state.get("topic") or ""
        )

    def set_topics(self, topics, chosen=None):
        self.topic_var.set("")
        self.topics_list.delete(0, "end")
        for topic in topics:
            self.topics_list.insert("end", topic)
        if chosen and chosen in topics:
            index = topics.index(chosen)
            self.topics_list.selection_set(index)
            self.topics_list.see(index)
        elif topics:
            self.topics_list.selection_set(0)

    def add_line(self, line):
        index = line.get("index", self.seen_lines)
        if index < self.seen_lines:
            return
        expression = line.get("expression")
        prefix = f"[{expression}] " if expression else ""
        self.append_text(self.script_text, prefix + line.get("text", "") + "\n\n")
        self.seen_lines = max(self.seen_lines, index + 1)

    def add_transcript(self, text):
        if not text:
            return
        self.log(f"Transcribed: {text}")

    def add_feedback(self, feedback):
        verdict = feedback.get("verdict")
        transcript = feedback.get("transcript", "")
        if verdict == "bad":
            self.log(f"[bad] {feedback.get('insult') or ''}  <- {transcript}")
        else:
            self.log(f"[{verdict}] {transcript}")

    def update_state_label(self, state=None, topic=None):
        if state is not None:
            self.current_state = state
        if topic is not None:
            self.current_topic = topic
        label = f"state: {self.current_state}"
        if self.current_topic:
            label += f"  |  topic: {self.current_topic}"
        if label != self.state_var.get():
            self.state_var.set(label)

    def clear_script(self):
        self.script_text.configure(state="normal")
        self.script_text.delete("1.0", "end")
        self.script_text.configure(state="disabled")
        self.seen_lines = 0

    def append_text(self, widget, text):
        widget.configure(state="normal")
        widget.insert("end", text)
        widget.see("end")
        widget.configure(state="disabled")

    def log(self, text):
        line = f"{time.strftime('%H:%M:%S')}  {text}\n"
        self.append_text(self.log_text, line)

    def close(self):
        self.running = False
        self.stop_event.set()
        client = self.client
        if client is not None:
            client.close()
        self.root.destroy()

    def shutdown(self):
        self.running = False
        self.stop_event.set()
        for thread in self.threads:
            thread.join(timeout=2)


def main():
    parser = argparse.ArgumentParser(description="Teleprompter API GUI client")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()

    root = tk.Tk()
    app = TeleprompterGui(root, args.host, args.port)
    root.mainloop()
    app.shutdown()


if __name__ == "__main__":
    main()
