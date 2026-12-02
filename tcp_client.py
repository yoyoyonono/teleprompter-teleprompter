# Client side of the raw TCP protocol described in tcp_protocol.py.

import itertools
import json
import socket
import threading

from tcp_protocol import FRAME_JPEG, FRAME_JSON, pack_frame, recv_frame


class TeleprompterClient:
    """Owns one TCP connection to the teleprompter server.

    Call connect(), then run read_loop() on a background thread (it blocks
    until the connection drops). on_event/on_frame are invoked from that
    thread for pushed messages; send_command() can be called from any
    thread and blocks for the matching response.
    """

    def __init__(self, host, port, on_event, on_frame):
        self.host = host
        self.port = port
        self.on_event = on_event
        self.on_frame = on_frame

        self.sock = None
        self.write_lock = threading.Lock()
        self.closed = False

        self._ids = itertools.count(1)
        self._pending_lock = threading.Lock()
        self._pending = {}

    def connect(self, timeout=10):
        sock = socket.create_connection((self.host, self.port), timeout=timeout)
        sock.settimeout(None)
        try:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        except OSError:
            pass
        self.sock = sock

    def close(self):
        with self.write_lock:
            if self.closed:
                return
            self.closed = True
            sock = self.sock
        if sock is not None:
            try:
                sock.close()
            except OSError:
                pass
        with self._pending_lock:
            pending = list(self._pending.values())
            self._pending.clear()
        for slot in pending:
            slot["event"].set()

    def read_loop(self):
        """Blocks, dispatching frames, until the connection drops."""
        sock = self.sock
        try:
            while True:
                frame = recv_frame(sock)
                if frame is None:
                    return
                type_byte, payload = frame
                if type_byte == FRAME_JPEG:
                    self.on_frame(payload)
                    continue
                if type_byte != FRAME_JSON:
                    continue
                try:
                    message = json.loads(payload.decode("utf-8"))
                except Exception:
                    continue
                if message.get("type") == "response":
                    self._resolve(message)
                else:
                    self.on_event(message)
        finally:
            self.close()

    def _resolve(self, message):
        req_id = message.get("id")
        with self._pending_lock:
            slot = self._pending.pop(req_id, None)
        if slot is not None:
            slot["response"] = message
            slot["event"].set()

    def send_command(self, cmd, timeout=15, **fields):
        with self.write_lock:
            sock = None if self.closed else self.sock
        if sock is None:
            raise ConnectionError("not connected")

        req_id = next(self._ids)
        slot = {"event": threading.Event(), "response": None}
        with self._pending_lock:
            self._pending[req_id] = slot

        message = {"id": req_id, "cmd": cmd}
        message.update(fields)
        payload = json.dumps(message).encode("utf-8")
        try:
            with self.write_lock:
                if self.closed:
                    raise ConnectionError("not connected")
                sock.sendall(pack_frame(FRAME_JSON, payload))
        except OSError as exc:
            with self._pending_lock:
                self._pending.pop(req_id, None)
            raise ConnectionError(str(exc)) from exc

        if not slot["event"].wait(timeout):
            with self._pending_lock:
                self._pending.pop(req_id, None)
            raise TimeoutError(f"no response to {cmd!r}")

        response = slot["response"]
        if response is None:
            raise ConnectionError("connection closed")
        if not response.get("ok", False):
            raise RuntimeError(response.get("error") or f"{cmd} failed")
        return response
