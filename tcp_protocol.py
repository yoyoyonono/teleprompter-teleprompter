# Wire format shared by the server (api.py) and clients (client.py,
# gui_client/gui_client.py).
#
# Every message is a 4-byte big-endian length prefix N, followed by N bytes:
# a 1-byte type tag then the payload.
#
#   type 0x01 (JSON)  payload is UTF-8 JSON text.
#                     Client -> server: {"id": <int>, "cmd": "...", ...}
#                     Server -> client: {"type": "...", ...}
#   type 0x02 (JPEG)  payload is one raw camera frame (server -> client only).
#
# Only one client may be connected at a time; the server tells a second
# client why and closes the connection immediately (type JSON,
# {"type": "rejected", "data": {"reason": "..."}})

import struct

FRAME_JSON = 0x01
FRAME_JPEG = 0x02

HEADER = struct.Struct(">I")


def pack_frame(type_byte: int, payload: bytes) -> bytes:
    return HEADER.pack(len(payload) + 1) + bytes((type_byte,)) + payload


def recv_exact(sock, n: int):
    """Read exactly n bytes from sock, or None on EOF/disconnect/error.

    An abrupt close on the other end (e.g. a crashed or force-quit client,
    or one that still has unread data buffered) can make the OS send a
    RST instead of a clean FIN, which surfaces here as ConnectionResetError
    or a similar OSError. Treat that the same as a normal disconnect
    instead of letting it blow up the caller's thread.
    """
    chunks = []
    remaining = n
    while remaining > 0:
        try:
            chunk = sock.recv(remaining)
        except OSError:
            return None
        if not chunk:
            return None
        chunks.append(chunk)
        remaining -= len(chunk)
    return b"".join(chunks)


def recv_frame(sock):
    """Read one (type_byte, payload) frame from sock, or None on disconnect."""
    header = recv_exact(sock, HEADER.size)
    if header is None:
        return None
    (length,) = HEADER.unpack(header)
    if length < 1:
        return None
    body = recv_exact(sock, length)
    if body is None:
        return None
    return body[0], body[1:]
