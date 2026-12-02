import re
import threading
import time

from ai import ai_init, send_message
from tts import speak


class Session:
    def __init__(self):
        self.lock = threading.RLock()
        self.ai_lock = threading.Lock()
        self.needs_more_lock = threading.Lock()
        self.needs_more = 0
        self.state = "idle"
        self.topics = []
        self.topic = None
        self.lines = []
        self.transcripts = []
        self.feedback = []
        self.partial = ""
        self.emotion = ""
        self.error = None
        self._running = False
        self._generate_thread = None
        self._publish = lambda event_type, data: None
        # Bumped on every start()/choose_topic()/stop() so that an AI call
        # started by an earlier session/topic can't land after a newer one
        # has already reset state (e.g. a user clicking Start/New Topic
        # again before the previous round trip finished).
        self._epoch = 0

    def set_publisher(self, publish):
        self._publish = publish

    def publish(self, event_type, data):
        try:
            self._publish(event_type, data)
        except Exception:
            pass

    def _set_state(self, state, **extra):
        with self.lock:
            self.state = state
        payload = {"state": state}
        payload.update(extra)
        self.publish("status", payload)

    def snapshot(self):
        with self.lock:
            return {
                "state": self.state,
                "topics": list(self.topics),
                "topic": self.topic,
                "lines": list(self.lines),
                "transcripts": list(self.transcripts),
                "feedback": list(self.feedback),
                "partial": self.partial,
                "emotion": self.emotion,
                "error": self.error,
            }

    def start(self):
        with self.lock:
            self.lines = []
            self.transcripts = []
            self.feedback = []
            self.partial = ""
            self.topic = None
            self.error = None
            self.topics = []
            self._running = False
            self._epoch += 1
        with self.needs_more_lock:
            self.needs_more = 0

        try:
            with self.ai_lock:
                response = ai_init()
        except Exception as e:
            with self.lock:
                self.error = str(e)
            self._set_state("error")
            raise

        topics = [t.strip() for t in response.partition(' ')[-1].split(',') if t.strip()]
        with self.lock:
            self.topics = topics
        self._set_state("awaiting_topic")
        return topics

    def choose_topic(self, topic):
        with self.lock:
            if self.state != "awaiting_topic":
                raise ValueError(f"cannot choose topic in state {self.state}")
            self.topic = topic
            self._running = True
            self._epoch += 1
            epoch = self._epoch
        with self.needs_more_lock:
            self.needs_more = 2

        # The response to [topic] is unused ([ok]), so send it in the
        # background instead of making the client wait on the AI round trip.
        self._set_state("running", topic=topic)

        def worker():
            try:
                with self.ai_lock:
                    send_message(f'[topic], {topic}')
            except Exception as e:
                self.publish("error", {"message": str(e)})
            with self.lock:
                if epoch != self._epoch:
                    # Superseded by a newer start()/choose_topic()/stop().
                    return
                start_generate = (
                    self._generate_thread is None or not self._generate_thread.is_alive()
                )
            if start_generate:
                self._generate_thread = threading.Thread(target=self._generate_loop, daemon=True)
                self._generate_thread.start()

        threading.Thread(target=worker, daemon=True).start()

    def stop(self):
        with self.lock:
            self._running = False
            self.partial = ""
            self._epoch += 1
        self._set_state("stopped")

    def _generate_loop(self):
        while True:
            with self.lock:
                running = self._running
                epoch = self._epoch
            if not running:
                time.sleep(0.1)
                continue

            with self.needs_more_lock:
                should_generate = self.needs_more > 0
                if should_generate:
                    self.needs_more -= 1

            if not should_generate:
                time.sleep(0.05)
                continue

            try:
                with self.ai_lock:
                    raw = send_message('[speech]')
                self._add_line(raw, epoch)
            except Exception as e:
                with self.needs_more_lock:
                    self.needs_more += 1
                self.publish("error", {"message": str(e)})
                time.sleep(1)

    def _add_line(self, raw, epoch):
        raw = (raw or "").strip()
        if not raw:
            return
        expression = ""
        text = raw
        match = re.match(r"^\[([^\]]+)\]\s*(.*)$", raw, re.S)
        if match:
            expression = match.group(1).strip()
            text = match.group(2).strip()
        with self.lock:
            if not self._running or epoch != self._epoch:
                # A newer start()/choose_topic()/stop() superseded this
                # in-flight AI call; drop the stale line.
                return
            item = {
                "index": len(self.lines),
                "text": text,
                "expression": expression,
                "raw": raw,
            }
            self.lines.append(item)
        self.publish("speech", item)

    def on_partial(self, text):
        text = (text or "").strip()
        with self.lock:
            if not self._running:
                return
            self.partial = text
        if text:
            self.publish("transcript", {"text": text, "final": False})

    def on_final(self, text):
        text = (text or "").strip().lower()
        if not text:
            return
        with self.lock:
            self.partial = ""
            if not self._running:
                return
            emotion = self.emotion
            epoch = self._epoch
            self.transcripts.append(text)
        self.publish("transcript", {"text": text, "final": True})

        try:
            with self.ai_lock:
                response = send_message(f'[compare] [{emotion}] {text}')
        except Exception as e:
            self.publish("error", {"message": str(e)})
            return

        with self.lock:
            if not self._running or epoch != self._epoch:
                # Session was stopped/restarted while the AI call was
                # in flight; this feedback no longer applies.
                return

        lower = response.lower()
        if "[ignore]" in lower:
            verdict = "ignore"
        elif "[bad]" in lower:
            verdict = "bad"
        else:
            verdict = "good"

        insult = None
        if verdict == "bad":
            insult = re.sub(r'^\s*(?:\[[^\]]*\]\s*)+', '', response).strip() or None

        item = {
            "verdict": verdict,
            "insult": insult,
            "transcript": text,
            "expression": emotion,
            "raw": response,
        }
        with self.lock:
            if not self._running or epoch != self._epoch:
                return
            self.feedback.append(item)
        self.publish("feedback", item)

        if verdict == "bad" and insult:
            try:
                speak(insult)
            except Exception as e:
                self.publish("error", {"message": str(e)})

        if "needs_more" in lower:
            with self.needs_more_lock:
                self.needs_more += 1

    def set_emotion(self, emotion):
        emotion = (emotion or "").strip()
        with self.lock:
            self.emotion = emotion
        self.publish("emotion", {"emotion": emotion})
