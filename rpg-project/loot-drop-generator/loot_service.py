# Loot Drop Generator microservice
# Other programs send a zone name and get back one random item from that zone.
# Communication: ZeroMQ REQ/REP over TCP with JSON messages (see README.md).

import json
import random

import zmq

PORT = 5557

LOOT_TABLES = {
    "Dark Forest": [
        {"name": "Rusty Sword", "type": "weapon", "description": "Old, but still sharp."},
        {"name": "Health Potion", "type": "potion", "description": "Restores health."},
        {"name": "Wooden Shield", "type": "armor", "description": "Light and sturdy."},
        {"name": "Leather Boots", "type": "armor", "description": "Good for long walks."},
    ],
    "Sunken Crypt": [
        {"name": "Iron Dagger", "type": "weapon", "description": "Quick and light."},
        {"name": "Health Potion", "type": "potion", "description": "Restores health."},
        {"name": "Bronze Helmet", "type": "armor", "description": "Dented, but protective."},
    ],
}

BAD_REQUEST = 'request must be a JSON object like {"zone": "Dark Forest"}'


def parse_request(raw_request):
    """Return the request as a dict, or None if it isn't a JSON object."""
    try:
        request = json.loads(raw_request)
    except (ValueError, RecursionError):
        return None
    return request if isinstance(request, dict) else None


def find_zone(name):
    """Return the zone's official name (ignoring case and spaces), or None."""
    if not isinstance(name, str):
        return None
    for zone in LOOT_TABLES:
        if zone.lower() == name.strip().lower():
            return zone
    return None


def make_reply(raw_request):
    """Turn raw request bytes into a reply: one item, or an error message."""
    request = parse_request(raw_request)
    if request is None:
        return {"error": BAD_REQUEST}
    zone = find_zone(request.get("zone"))
    if zone is None:
        return {"error": f"Unknown or missing zone. Valid zones: {', '.join(LOOT_TABLES)}"}
    return dict(random.choice(LOOT_TABLES[zone]))


def main():
    context = zmq.Context()
    socket = context.socket(zmq.REP)  # REP: must send one reply per request received
    socket.bind(f"tcp://*:{PORT}")
    print(f"Loot Drop Generator listening on port {PORT} (Ctrl+C to stop)")
    try:
        while True:
            socket.send_json(make_reply(socket.recv()))
    except KeyboardInterrupt:
        print("\nService stopped.")


if __name__ == "__main__":
    main()
