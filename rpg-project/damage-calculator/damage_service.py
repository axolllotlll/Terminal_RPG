# Damage Calculator microservice
# Other programs send an attack value and a defense value and get back the damage.
# Damage = attack minus defense, with a minimum of 1.
# Communication: ZeroMQ REQ/REP over TCP with JSON messages (see README.md).

import json

import zmq

PORT = 5558
MIN_DAMAGE = 1

BAD_REQUEST = 'request must be a JSON object like {"attack": 12, "defense": 5}'


def parse_request(raw_request):
    """Return the request as a dict, or None if it isn't a JSON object."""
    try:
        request = json.loads(raw_request)
    except (ValueError, RecursionError):
        return None
    return request if isinstance(request, dict) else None


def is_valid_stat(value):
    """A stat must be a whole number that is 0 or more (True/False don't count)."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def find_bad_field(request):
    """Return the name of the first invalid stat, or None if both are fine."""
    for field in ("attack", "defense"):
        if not is_valid_stat(request.get(field)):
            return field
    return None


def make_reply(raw_request):
    """Turn raw request bytes into a reply: the damage, or an error message."""
    request = parse_request(raw_request)
    if request is None:
        return {"error": BAD_REQUEST}
    bad_field = find_bad_field(request)
    if bad_field is not None:
        return {"error": f"'{bad_field}' must be a whole number that is 0 or more, "
                         f"like {{\"attack\": 12, \"defense\": 5}}"}
    return {"damage": max(MIN_DAMAGE, request["attack"] - request["defense"])}


def main():
    context = zmq.Context()
    socket = context.socket(zmq.REP)  # REP: must send one reply per request received
    socket.bind(f"tcp://*:{PORT}")
    print(f"Damage Calculator listening on port {PORT} (Ctrl+C to stop)")
    try:
        while True:
            socket.send_json(make_reply(socket.recv()))
    except KeyboardInterrupt:
        print("\nService stopped.")


if __name__ == "__main__":
    main()
