# Checks the requirement: the reply comes within 200 ms even with 1,000 scores stored.
# Start highscore_service.py first (ideally with a fresh highscores.json), then run:
#   python performance_test.py

import time

import zmq

LIMIT_MS = 200
SCORES_TO_STORE = 1000


def request(socket, message):
    socket.send_json(message)
    return socket.recv_json()


def main():
    context = zmq.Context()
    socket = context.socket(zmq.REQ)
    socket.connect("tcp://localhost:5559")

    for i in range(SCORES_TO_STORE):
        request(socket, {"action": "save", "name": f"Player{i}", "score": i})
    print(f"Saved {SCORES_TO_STORE} scores.")

    times = []
    for _ in range(5):
        start = time.perf_counter()
        request(socket, {"action": "top", "count": 3})
        times.append((time.perf_counter() - start) * 1000)
    slowest = max(times)
    print(f"Top-3 request times (ms): {[round(t, 1) for t in times]}")
    print(f"Slowest {slowest:.1f} ms -> {'PASS' if slowest < LIMIT_MS else 'FAIL'} (limit {LIMIT_MS} ms)")


if __name__ == "__main__":
    main()
