# Test program for the Loot Drop Generator.
# Start loot_service.py in another terminal first, then run: python test_client.py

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
    socket.connect("tcp://localhost:5557")

    show(socket, "Dark Forest", {"zone": "Dark Forest"})
    show(socket, "sunken crypt (lowercase)", {"zone": "sunken crypt"})
    show(socket, "unknown zone", {"zone": "Moon"})
    show(socket, "missing zone", {})
    show(socket, "zone is a number", {"zone": 5})
    show(socket, "garbage bytes", b"this is not json")

    failures = sum("error" not in send(socket, {"zone": "Moon"})[0] for _ in range(100))
    print(f"100 invalid requests in a row -> {failures} wrongly accepted")
    show(socket, "valid request afterwards", {"zone": "Dark Forest"})


if __name__ == "__main__":
    main()
