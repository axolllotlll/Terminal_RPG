"""Client code for the microservices the RPG calls.

Every service speaks ZeroMQ REQ/REP over TCP with JSON messages (see each service's
README for its contract). Each call opens a fresh socket, waits at most TIMEOUT_MS for
the reply, and raises ServiceError with a message that is fit to show the player if
anything goes wrong. That way a service that is down never freezes or crashes the game.
"""

import zmq

HOST = "localhost"
TIMEOUT_MS = 1500

SERVICES = {
    "random": {"title": "Random Number", "port": 5556},
    "loot": {"title": "Loot Drop Generator", "port": 5557},
    "damage": {"title": "Damage Calculator", "port": 5558},
    "highscore": {"title": "Highscore Keeper", "port": 5559},
}

_context = zmq.Context()


class ServiceError(Exception):
    """A microservice could not be reached, or it replied with an error."""


def _open_socket(service):
    """Open a REQ socket connected to the service."""
    socket = _context.socket(zmq.REQ)
    socket.setsockopt(zmq.LINGER, 0)  # don't hang around when closing after a timeout
    socket.connect(f"tcp://{HOST}:{SERVICES[service]['port']}")
    return socket


def _exchange(service, request):
    """Send one request and return the reply. Raises ServiceError if nobody answers."""
    info = SERVICES[service]
    socket = _open_socket(service)
    try:
        socket.send_json(request)
        if not socket.poll(TIMEOUT_MS):
            raise ServiceError(f"The {info['title']} service did not answer "
                               f"on port {info['port']}.")
        return socket.recv_json()
    finally:
        socket.close()


def call(service, request):
    """Call a service and return its reply (a dict). Raises ServiceError on any problem."""
    title = SERVICES[service]["title"]
    try:
        reply = _exchange(service, request)
    except ValueError:
        raise ServiceError(f"The {title} service sent a reply that was not JSON.")
    if not isinstance(reply, dict):
        raise ServiceError(f"The {title} service sent an unexpected reply.")
    if "error" in reply:
        raise ServiceError(f"The {title} service said: {reply['error']}")
    return reply


def _field(service, reply, key):
    """Return reply[key], or raise ServiceError if the service left it out."""
    if key not in reply:
        title = SERVICES[service]["title"]
        raise ServiceError(f"The {title} service reply was missing '{key}'.")
    return reply[key]


def random_number(low, high):
    """Ask the Random Number service for a whole number from low to high."""
    return _field("random", call("random", {"min": low, "max": high}), "number")


def random_choice(options):
    """Pick one item from a list using the Random Number service."""
    index = random_number(0, len(options) - 1)
    if not isinstance(index, int) or not 0 <= index < len(options):
        raise ServiceError("The Random Number service sent a number outside the range.")
    return options[index]


def loot_for_zone(zone_name):
    """Ask the Loot Drop Generator for one item (name, type, description)."""
    return call("loot", {"zone": zone_name})


def damage(attack, defense):
    """Ask the Damage Calculator how much damage one hit does."""
    return _field("damage", call("damage", {"attack": attack, "defense": defense}), "damage")


def save_score(name, score):
    """Ask the Highscore Keeper to store a score."""
    call("highscore", {"action": "save", "name": name, "score": score})


def top_scores(count):
    """Ask the Highscore Keeper for the best `count` scores, highest first."""
    return _field("highscore", call("highscore", {"action": "top", "count": count}), "scores")
