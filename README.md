# teleprompter-teleprompter

## Server

```sh
.venv/bin/python hookup.py
```

Listens on a raw TCP socket at `0.0.0.0:8000` (no HTTP). See `PROTOCOL.md` for
the wire format: one connection carries commands, state, live events, and
camera frames. Only one client may be connected at a time; a second
connection is told why and closed immediately.

### Camera performance

The Pi captures at 640×480 with 30 fps requested and streams a 320px-wide JPEG
preview targeting 20 fps. The OpenCV camera window stays visible. Face detection
runs every third frame; emotion analysis runs in a separate worker.

The server uses `v4l2-ctl` (from the `v4l-utils` package, installed on this Pi) to
disable `/dev/video0`'s `exposure_dynamic_framerate` control at startup. This keeps
the webcam from halving its frame rate in low light.

For frame-rate diagnostics, start the server with `VISION_STATS=1` or the GUI
with `GUI_STATS=1`, for example:

```sh
VISION_STATS=1 .venv/bin/python hookup.py
GUI_STATS=1 .venv/bin/python gui_client/gui_client.py
```

The GUI reports received/rendered fps and image-update timings. Actual frame
rates depend on Pi load and power throttling.

## CLI client (test harness)

```sh
.venv/bin/python client.py --host 127.0.0.1 --port 8000
```

## GUI client

```sh
.venv/bin/python gui_client/gui_client.py
```

Tk desktop client with topics, teleprompter script, transcripts/feedback, emotion,
and the camera stream. See `gui_client/README.md` for controls.

## Protocol

See `PROTOCOL.md` for the full raw-TCP wire format. `tcp_protocol.py` has the
framing helpers shared by the server and clients; `tcp_client.py` is the
client-side connection helper used by `client.py` and `gui_client/gui_client.py`.
