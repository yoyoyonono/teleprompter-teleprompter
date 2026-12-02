# GUI client

A basic Tk desktop client for the teleprompter server. It connects over the
raw TCP protocol described in `../PROTOCOL.md`: one socket carries the
`start`/`topic`/`stop`/`state` commands, live speech/transcript/feedback/
emotion/status events, and the camera frames.

## Run

Start the server first:

```sh
.venv/bin/python hookup.py
```

Then, from the repo root:

```sh
.venv/bin/python gui_client/gui_client.py
```

Options:

```sh
.venv/bin/python gui_client/gui_client.py --host 192.168.1.50 --port 8000
```

## Use

- **F5** or **Start** does everything in one click: starts a session, fetches
  topics, and starts a custom typed topic or a random one.
- **F6** or **New Topic** restarts with the topic selected in the list (or the
  typed custom topic). Double-clicking a topic also works.
- Press **Enter** in the topic box to start the typed topic.
- The script appears in the Teleprompter pane.
- Transcripts, feedback, and errors appear in the lower pane.
- Camera boxes/emotion come from the pre-annotated stream.
- **F7** stops the session. **Ctrl+Q** closes the client.

Only one TCP client can connect at a time, so close `client.py` before
running the GUI.
