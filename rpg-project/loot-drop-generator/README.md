# Loot Drop Generator Microservice

## What it does
Returns one random item from the loot table of a zone you name. The zones are **Dark Forest** and **Sunken Crypt** (case does not matter). Every item has a `name`, a `type` (weapon, armor, or potion), and a `description`. A request with an unknown or missing zone gets an error message that lists the valid zones, and the service keeps running.

## How to run it
```
pip install pyzmq
python loot_service.py
```
The service listens on `tcp://localhost:5557`.

## How to REQUEST data
Connect a ZeroMQ REQ socket to `tcp://localhost:5557` and send a JSON object with one field:

- `zone` (text, required): `"Dark Forest"` or `"Sunken Crypt"`

```python
import zmq

context = zmq.Context()
socket = context.socket(zmq.REQ)
socket.connect("tcp://localhost:5557")

socket.send_json({"zone": "Dark Forest"})
```

## How to RECEIVE data
Read the reply from the same socket right after sending. It is a JSON object.

A valid zone returns one item:
```json
{"name": "Rusty Sword", "type": "weapon", "description": "Old, but still sharp."}
```
An unknown or missing zone (or a request that is not a JSON object) returns an error:
```json
{"error": "Unknown or missing zone. Valid zones: Dark Forest, Sunken Crypt"}
```

```python
reply = socket.recv_json()
if "error" in reply:
    print("Problem:", reply["error"])
else:
    print("Found", reply["name"])
```

## UML sequence diagram
```mermaid
sequenceDiagram
    participant P as Calling program
    participant S as Loot Drop Generator

    P->>S: Send JSON {"zone": "Dark Forest"} over ZeroMQ REQ socket to tcp://localhost:5557
    activate S
    Note over S: recv() waits for the request
    S->>S: make_reply(raw_request)
    S->>S: parse_request(raw_request)
    S->>S: find_zone(name)
    alt zone is valid
        S->>S: random.choice(LOOT_TABLES[zone])
        S-->>P: send_json({"name": ..., "type": ..., "description": ...})
    else zone unknown/missing or bad request
        S-->>P: send_json({"error": "..."})
    end
    deactivate S
    Note over P: Receive the reply with recv_json()
```

## Test program
`test_client.py` calls the service with valid zones, bad zones, garbage input, and 100 invalid requests in a row followed by a valid one, and prints each reply with its response time in milliseconds.
