# Teleprompter raw TCP protocol

The server speaks a single raw TCP protocol on `0.0.0.0:8000` — no HTTP,
WebSocket, or MJPEG. One persistent connection carries commands, state,
live events, and camera frames. Only one client may be connected at a
time; a second connection attempt is told why and closed immediately.

Implementation: `tcp_protocol.py` (shared framing), `api.py` (server),
`tcp_client.py` (client helper used by `client.py` and the GUI).

## Framing

Every message is:

```
4 bytes   big-endian unsigned length N (of everything that follows)
1 byte    type tag
N-1 bytes payload
```

Type tags:

- `0x01` **JSON** — payload is UTF-8 JSON text.
- `0x02` **JPEG** — payload is one raw camera frame (server → client only).

## On connect

The server immediately sends one JSON message:

```json
{"type": "state", "data": { ...snapshot... }}
```

or, if another client is already connected:

```json
{"type": "rejected", "data": {"reason": "a client is already connected"}}
```
followed by closing the connection.

## Commands (client → server, JSON)

```json
{"id": 1, "cmd": "state"}
{"id": 2, "cmd": "start"}
{"id": 3, "cmd": "topic", "topic": "cats"}
{"id": 4, "cmd": "stop"}
```

`id` is optional and echoed back in the response so a client can match
replies to requests; any JSON-serializable value works.

## Command responses (server → client, JSON)

```json
{"type": "response", "id": 2, "cmd": "start", "ok": true, "topics": ["cats", "dogs", ...]}
{"type": "response", "id": 4, "cmd": "stop", "ok": true}
{"type": "response", "id": 1, "cmd": "state", "ok": true, "state": { ...snapshot... }}
{"type": "response", "id": 3, "cmd": "topic", "ok": false, "error": "cannot choose topic in state stopped"}
```

The snapshot object (used in both the `state` command response and the
on-connect push) has the same shape as before:

```json
{
  "state": "idle|awaiting_topic|running|stopped|error",
  "topics": ["..."],
  "topic": "..." or null,
  "lines": [{"index": 0, "text": "...", "expression": "happy", "raw": "..."}],
  "transcripts": ["..."],
  "feedback": [{"verdict": "good|bad|ignore", "insult": "..." or null, "transcript": "...", "expression": "...", "raw": "..."}],
  "partial": "...",
  "emotion": "...",
  "error": "..." or null
}
```

## Live events (server → client, JSON, unsolicited)

Same event types/shapes as before:

```json
{"type": "status", "data": {"state": "running", "topic": "cats"}}
{"type": "speech", "data": {"index": 0, "text": "...", "expression": "happy", "raw": "..."}}
{"type": "transcript", "data": {"text": "...", "final": true}}
{"type": "feedback", "data": {"verdict": "bad", "insult": "...", "transcript": "...", "expression": "...", "raw": "..."}}
{"type": "emotion", "data": {"emotion": "happy"}}
{"type": "error", "data": {"message": "..."}}
```

## Camera frames (server → client, type `0x02`)

Pushed continuously while connected, same cadence as the old MJPEG stream
(~20 fps target). Each frame is one complete JPEG image, no wrapper.
