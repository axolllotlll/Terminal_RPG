# Test program for the Highscore Keeper.
# Start highscore_service.py in another terminal first, then run:
#   python test_client.py        (runs every test)
#   python test_client.py top    (only asks for the top 3; use it after restarting the
#                                 service to show scores were kept)
# Running the full test saves 4 more scores each time. Delete highscores.json to reset.

import sys
import time

import zmq


def send(socket, request):
    """Send one request (a dict, or raw bytes) and return (reply, milliseconds)."""
    start = time.perf_counter()
    if isinstance(request, bytes):
        socket.send(request)
    else:
        socket.send_json(request)
    reply = socket.recv_json()
    return reply, (time.perf_counter() - start) * 1000


def show(socket, label, request):
    reply, ms = send(socket, request)
    print(f"{label:26} -> {reply}  ({ms:.1f} ms)")


def run_save_tests(socket):
    show(socket, "save Aldric 120", {"action": "save", "name": "Aldric", "score": 120})
    show(socket, "save Zara 300", {"action": "save", "name": "Zara", "score": 300})
    show(socket, "save Bo 50", {"action": "save", "name": "Bo", "score": 50})
    show(socket, "save Mira 210", {"action": "save", "name": "Mira", "score": 210})


def run_error_tests(socket):
    show(socket, "empty name", {"action": "save", "name": "  ", "score": 5})
    show(socket, "negative score", {"action": "save", "name": "Cy", "score": -1})
    show(socket, "text score", {"action": "save", "name": "Cy", "score": "lots"})
    show(socket, "count of 0", {"action": "top", "count": 0})
    show(socket, "unknown action", {"action": "delete"})
    show(socket, "action is a list", {"action": ["top"]})
    show(socket, "garbage bytes", b"this is not json")


def main():
    context = zmq.Context()
    socket = context.socket(zmq.REQ)
    socket.connect("tcp://localhost:5559")

    if "top" not in sys.argv:
        run_save_tests(socket)
        run_error_tests(socket)
    show(socket, "top 3", {"action": "top", "count": 3})


if __name__ == "__main__":
    main()
