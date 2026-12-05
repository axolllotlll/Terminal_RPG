# Damage Calculator Microservice

## What it does
Takes an attacker's attack value and a defender's defense value and returns the damage: **attack minus defense, with a minimum of 1**. Both values must be whole numbers that are 0 or more. Anything else gets an error message that names the bad field and shows a valid example, and the service keeps running.

## How to run it
```
pip install pyzmq
python damage_service.py
```
The service listens on `tcp://localhost:5558`.

## How to REQUEST data
Connect a ZeroMQ REQ socket to `tcp://localhost:5558` and send a JSON object with two fields:

- `attack` (whole number, 0 or more, required)
- `defense` (whole number, 0 or more, required)

```python
import zmq

context = zmq.Context()
socket = context.socket(zmq.REQ)
socket.connect("tcp://localhost:5558")

socket.send_json({"attack": 12, "defense": 5})
```

## How to RECEIVE data
Read the reply from the same socket right after sending. It is a JSON object.

A valid request returns the damage:
```json
{"damage": 7}
```
An invalid request returns an error that says which field is wrong:
```json
{"error": "'attack' must be a whole number that is 0 or more, like {\"attack\": 12, \"defense\": 5}"}
```

```python
reply = socket.recv_json()
if "error" in reply:
    print("Problem:", reply["error"])
else:
    print("Damage:", reply["damage"])
```

## UML sequence diagram
```mermaid
sequenceDiagram
    participant P as Calling program
    participant S as Damage Calculator

    P->>S: Send JSON {"attack": 12, "defense": 5} over ZeroMQ REQ socket to tcp://localhost:5558
    activate S
    Note over S: recv() waits for the request
    S->>S: make_reply(raw_request)
    S->>S: parse_request(raw_request)
    S->>S: find_bad_field(request)
    alt both stats are valid
        S->>S: max(1, attack - defense)
        S-->>P: send_json({"damage": 7})
    else a stat is invalid or the request is bad
        S-->>P: send_json({"error": "..."})
    end
    deactivate S
    Note over P: Receive the reply with recv_json()
```

## Test program
`test_client.py` calls the service with normal values, a defense higher than the attack (damage stays at 1), negative, non-integer, text and missing values, and garbage input, and prints each reply with its response time in milliseconds.
