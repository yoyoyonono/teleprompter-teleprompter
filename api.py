# Raw TCP server implementing the protocol described in tcp_protocol.py.
# Replaces the previous FastAPI/HTTP + WebSocket + MJPEG stack: one TCP
# socket per client carries commands, state, live events, and camera
# frames.

import json
import socket
import threading
import time

from tcp_protocol import FRAME_JPEG, FRAME_JSON, pack_frame, recv_frame


class ClientWriter:
    """Serializes writes to one client's TCP socket."""

    def __init__(self, sock):
        self.sock = sock
        self.lock = threading.Lock()
        self.closed = False

    def _send(self, type_byte, payload: bytes) -> bool:
        frame = pack_frame(type_byte, payload)
        with self.lock:
            if self.closed:
                return False
            try:
                self.sock.sendall(frame)
            except OSError:
                self.closed = True
                return False
        return True

    def send_json(self, obj) -> bool:
        return self._send(FRAME_JSON, json.dumps(obj).encode("utf-8"))

    def send_jpeg(self, data: bytes) -> bool:
        return self._send(FRAME_JPEG, data)

    def close(self):
        with self.lock:
            if self.closed:
                return
            self.closed = True
            sock = self.sock
        try:
            sock.close()
        except OSError:
            pass


class TcpServer:
    """Accepts one client at a time and speaks the teleprompter protocol."""

    def __init__(self, session, frame_queue=None, host="0.0.0.0", port=8000):
        self.session = session
        self.frame_queue = frame_queue
        self.host = host
        self.port = port

        self.client_lock = threading.Lock()
        self.client = None

        session.set_publisher(self._publish)

        if frame_queue is not None:
            threading.Thread(target=self._camera_reader, daemon=True).start()

    # ---------- plumbing shared with Session / vision ----------

    def _current_client(self):
        with self.client_lock:
            return self.client

    def _publish(self, event_type, data):
        client = self._current_client()
        if client is not None:
            client.send_json({"type": event_type, "data": data})

    def _camera_reader(self):
        while True:
            try:
                jpeg, emotion = self.frame_queue.get()
            except Exception:
                time.sleep(0.1)
                continue
            client = self._current_client()
            if jpeg and client is not None:
                client.send_jpeg(jpeg)
            self.session.set_emotion(emotion)

    # ---------- server loop ----------

    def serve_forever(self):
        listener = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        listener.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        listener.bind((self.host, self.port))
        listener.listen(5)
        print(f"TCP server listening on {self.host}:{self.port}")
        while True:
            conn, addr = listener.accept()
            threading.Thread(
                target=self._handle_client, args=(conn, addr), daemon=True
            ).start()

    def _handle_client(self, conn, addr):
        try:
            conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            pass
        writer = ClientWriter(conn)

        with self.client_lock:
            if self.client is not None:
                busy = True
            else:
                self.client = writer
                busy = False

        if busy:
            writer.send_json(
                {"type": "rejected", "data": {"reason": "a client is already connected"}}
            )
            writer.close()
            return

        print(f"client connected: {addr}")
        writer.send_json({"type": "state", "data": self.session.snapshot()})
        try:
            self._read_loop(conn, writer)
        finally:
            with self.client_lock:
                if self.client is writer:
                    self.client = None
            writer.close()
            print(f"client disconnected: {addr}")

    def _read_loop(self, conn, writer):
        while True:
            frame = recv_frame(conn)
            if frame is None:
                return
            type_byte, payload = frame
            if type_byte != FRAME_JSON:
                continue
            try:
                message = json.loads(payload.decode("utf-8"))
            except Exception:
                continue
            self._handle_command(message, writer)

    # ---------- commands ----------

    def _handle_command(self, message, writer):
        cmd = message.get("cmd")
        req_id = message.get("id")

        def respond(ok, **extra):
            payload = {"type": "response", "id": req_id, "cmd": cmd, "ok": ok}
            payload.update(extra)
            writer.send_json(payload)

        if cmd == "state":
            respond(True, state=self.session.snapshot())
            return

        if cmd == "start":
            with self.session.lock:
                state = self.session.state
            if state in ("running", "awaiting_topic"):
                respond(False, error="session already active")
                return
            try:
                topics = self.session.start()
            except Exception as e:
                respond(False, error=str(e))
                return
            respond(True, topics=topics)
            return

        if cmd == "topic":
            topic = (message.get("topic") or "").strip()
            if not topic:
                respond(False, error="missing topic")
                return
            try:
                self.session.choose_topic(topic)
            except ValueError as e:
                respond(False, error=str(e))
                return
            except Exception as e:
                respond(False, error=str(e))
                return
            respond(True)
            return

        if cmd == "stop":
            self.session.stop()
            respond(True)
            return

        respond(False, error=f"unknown command: {cmd!r}")


def run_server(session, frame_queue=None, host="0.0.0.0", port=8000):
    TcpServer(session, frame_queue=frame_queue, host=host, port=port).serve_forever()
