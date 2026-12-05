import zmq

context = zmq.Context()
socket = context.socket(zmq.REQ)
socket.connect("tcp://localhost:5556")

tests = [
    ("range 1-1000", {"min": 1, "max": 1000}),
    ("no parameters (defaults)", {}),
    ("min bigger than max", {"min": 10, "max": 5}),
    ("not integers", {"min": "a", "max": "b"}),
]
for label, request in tests:
    socket.send_json(request)
    print(f"{label:28} -> {socket.recv_json()}")

socket.send(b"this is not json")
print(f"{'garbage bytes':28} -> {socket.recv_json()}")

socket.send_json({"min": 5, "max": 5})
print(f"{'valid again after errors':28} -> {socket.recv_json()}")
