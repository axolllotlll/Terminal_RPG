# Test program for the Damage Calculator.
# Start damage_service.py in another terminal first, then run: python test_client.py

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
    print(f"{label:28} -> {reply}  ({ms:.1f} ms)")


def main():
    context = zmq.Context()
    socket = context.socket(zmq.REQ)
    socket.connect("tcp://localhost:5558")

    show(socket, "attack 12, defense 5", {"attack": 12, "defense": 5})
    show(socket, "defense higher (min 1)", {"attack": 3, "defense": 10})
    show(socket, "zero stats", {"attack": 0, "defense": 0})
    show(socket, "negative attack", {"attack": -4, "defense": 5})
    show(socket, "non-integer attack", {"attack": 1.5, "defense": 5})
    show(socket, "text defense", {"attack": 12, "defense": "high"})
    show(socket, "missing defense", {"attack": 12})
    show(socket, "garbage bytes", b"this is not json")
    show(socket, "valid request afterwards", {"attack": 20, "defense": 8})


if __name__ == "__main__":
    main()
