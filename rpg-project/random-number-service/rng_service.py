# random number microservice
# small program to allow other progams to ask for a random number
# use of ZeroMQ(zmq) to recive reuests and send replies

import json
import random
import zmq

PORT = 5556 # network port that the service listens on

# deflauts for when there is no min or max set from caller
DEFAULT_MIN = 1
DEFAULT_MAX = 1000


def make_reply(raw_request):
    """Turn the raw bytes of a request into a reply dictionary."""
    # make sure that the request is a valid
    # JSON object like {"min": 1, "max": 10}
    # not a list, number or garbage
    try:
        request = json.loads(raw_request)
        if not isinstance(request, dict):
            raise ValueError
    except ValueError:
        return {"error": "request must be a JSON object like {\"min\": 1, \"max\": 1000}"}

    # check if both values are whole numbers and min is not bigger than max
    low = request.get("min", DEFAULT_MIN)
    high = request.get("max", DEFAULT_MAX)
    is_int = lambda n: isinstance(n, int) and not isinstance(n, bool)
    if not (is_int(low) and is_int(high)) or low > high:
        return {"error": "min and max must be integers with min <= max"}

    # everthing is valid so pick a number from low to high
    return {"number": random.randint(low, high)}


def main():
    # set up object
    context = zmq.Context()

    # waits for a request and must send exactly 
    # one reply before it accepts another request
    socket = context.socket(zmq.REP)

    # starts listening on this port
    # accept connections from any address on this computer
    socket.bind(f"tcp://*:{PORT}")
    print(f"Random number service listening on port {PORT} (Ctrl+C to stop)")

    # continue running waiting for a request, answer it, and wait for the next one
    while True:
        raw_request = socket.recv()    # blocks here untill a request arrives
        socket.send_json(make_reply(raw_request))    # always reply to bad requests so the service does not get stuck

# run the service.
main()
