"""Record network, subprocess and file-write activity of every Python process.

Loaded through PYTHONPATH, so worker processes are covered too. Records the
attempt before the OS sandbox decides whether to allow it.
"""
import json
import os
import sys

_LOG = os.environ.get("AUDIT_LOG")
_WRITE = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC


def _emit(kind, detail):
    fd = os.open(_LOG, os.O_WRONLY | os.O_APPEND | os.O_CREAT, 0o644)
    try:
        os.write(fd, (json.dumps({"pid": os.getpid(), "kind": kind, "detail": detail}) + "\n").encode())
    finally:
        os.close(fd)


def _hook(event, args):
    if event in ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.bind", "socket.sendto"):
        _emit("net:" + event, repr(args[1:] if event in ("socket.connect", "socket.bind", "socket.sendto") else args)[:200])
    elif event == "subprocess.Popen":
        _emit("exec", repr(args[1])[:300])
    elif event == "open":
        path, mode, flags = args
        if isinstance(path, (str, bytes)) and isinstance(flags, int) and flags & _WRITE:
            path = os.fsdecode(path)
            if path != _LOG and path != os.devnull:
                _emit("write", os.path.abspath(path))


if _LOG:
    sys.addaudithook(_hook)
