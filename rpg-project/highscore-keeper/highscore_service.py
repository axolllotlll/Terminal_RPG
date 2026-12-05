# Highscore Keeper microservice
# Other programs can save a player's score and ask for the top N scores.
# Scores are kept in a JSON file, so they survive restarts of the service.
# Communication: ZeroMQ REQ/REP over TCP with JSON messages (see README.md).

import json
import os

import zmq

PORT = 5559
SCORE_FILE = os.environ.get("SCORE_FILE", "highscores.json")
DEFAULT_TOP_COUNT = 10
MAX_NAME_LENGTH = 16

BAD_REQUEST = 'request must be a JSON object like {"action": "top", "count": 3}'


def parse_request(raw_request):
    """Return the request as a dict, or None if it isn't a JSON object."""
    try:
        request = json.loads(raw_request)
    except (ValueError, RecursionError):
        return None
    return request if isinstance(request, dict) else None


def is_whole_number(value, minimum):
    """True for an int (not True/False) that is at least `minimum`."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= minimum


def is_valid_name(name):
    return isinstance(name, str) and 1 <= len(name.strip()) <= MAX_NAME_LENGTH


def load_scores():
    """Return the saved scores (an empty list if nothing is saved yet)."""
    if not os.path.exists(SCORE_FILE):
        return []
    with open(SCORE_FILE) as score_file:
        scores = json.load(score_file)
    if not isinstance(scores, list):
        raise ValueError("score file is not a list")
    return scores


def save_scores(scores):
    """Write to a temp file, then swap it in, so a crash can't corrupt the saved scores."""
    temp_path = SCORE_FILE + ".tmp"
    with open(temp_path, "w") as temp_file:
        json.dump(scores, temp_file)
    os.replace(temp_path, SCORE_FILE)


def handle_save(request):
    name, score = request.get("name"), request.get("score")
    if not is_valid_name(name):
        return {"error": f"'name' must be text, 1 to {MAX_NAME_LENGTH} characters, like \"Aldric\""}
    if not is_whole_number(score, minimum=0):
        return {"error": "'score' must be a whole number that is 0 or more, like 120"}
    scores = load_scores()
    scores.append({"name": name.strip(), "score": score})
    save_scores(scores)
    return {"status": "saved"}


def handle_top(request):
    count = request.get("count", DEFAULT_TOP_COUNT)
    if not is_whole_number(count, minimum=1):
        return {"error": "'count' must be a whole number that is 1 or more, like 3"}
    ranked = sorted(load_scores(), key=lambda entry: entry["score"], reverse=True)
    return {"scores": ranked[:count]}


HANDLERS = {"save": handle_save, "top": handle_top}


def make_reply(raw_request):
    """Turn raw request bytes into a reply dictionary (never raises)."""
    request = parse_request(raw_request)
    if request is None:
        return {"error": BAD_REQUEST}
    action = request.get("action")
    handler = HANDLERS.get(action) if isinstance(action, str) else None
    if handler is None:
        return {"error": "'action' must be \"save\" or \"top\""}
    try:
        return handler(request)
    except (OSError, ValueError, KeyError, TypeError):
        return {"error": "the score file could not be read or written"}


def main():
    context = zmq.Context()
    socket = context.socket(zmq.REP)  # REP: must send one reply per request received
    socket.bind(f"tcp://*:{PORT}")
    print(f"Highscore Keeper listening on port {PORT} (Ctrl+C to stop)")
    try:
        while True:
            socket.send_json(make_reply(socket.recv()))
    except KeyboardInterrupt:
        print("\nService stopped.")


if __name__ == "__main__":
    main()
