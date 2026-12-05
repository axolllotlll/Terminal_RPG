# Highscore Keeper Microservice

## What it does
Saves players' scores and returns the top N scores, highest first. Scores are stored in a JSON file (`highscores.json`, created on the first save), so they are still there after the service restarts. The file is written safely (to a temporary file first, then swapped in), and if the file is ever unreadable the service replies with an error instead of overwriting it. Bad requests get an error message and the service keeps running.

## How to run it
```
pip install pyzmq
python highscore_service.py
```
The service listens on `tcp://localhost:5559`. To store the scores somewhere else, set the `SCORE_FILE` environment variable.

## How to REQUEST data
Connect a ZeroMQ REQ socket to `tcp://localhost:5559` and send a JSON object with an `action`.

**Save a score**
- `action`: `"save"`
- `name` (text, 1 to 16 characters)
- `score` (whole number, 0 or more)

**Get the top scores**
- `action`: `"top"`
- `count` (whole number, 1 or more, optional, default 10)

```python
import zmq

context = zmq.Context()
socket = context.socket(zmq.REQ)
socket.connect("tcp://localhost:5559")

socket.send_json({"action": "save", "name": "Aldric", "score": 120})
# later:
socket.send_json({"action": "top", "count": 3})
```
(Send one request, then receive its reply, before sending the next.)

## How to RECEIVE data
Read the reply from the same socket right after sending. It is a JSON object.

Saving returns:
```json
{"status": "saved"}
```
Asking for the top scores returns the best scores first (fewer than `count` if fewer are stored):
```json
{"scores": [{"name": "Zara", "score": 300}, {"name": "Mira", "score": 210}, {"name": "Aldric", "score": 120}]}
```
Any problem returns an error that says what was wrong:
```json
{"error": "'score' must be a whole number that is 0 or more, like 120"}
```

```python
reply = socket.recv_json()
if "error" in reply:
    print("Problem:", reply["error"])
elif "scores" in reply:
    for entry in reply["scores"]:
        print(entry["name"], entry["score"])
```

## UML sequence diagram
```mermaid
sequenceDiagram
    participant P as Calling program
    participant S as Highscore Keeper
    participant F as highscores.json

    P->>S: Send JSON request over ZeroMQ REQ socket to tcp://localhost:5559
    activate S
    Note over S: recv() waits for the request
    S->>S: make_reply(raw_request)
    S->>S: parse_request(raw_request)
    alt action is "save" and name and score are valid
        S->>F: load_scores()
        F-->>S: existing scores
        S->>F: save_scores(scores + new score)
        S-->>P: send_json({"status": "saved"})
    else action is "top" and count is valid
        S->>F: load_scores()
        F-->>S: existing scores
        S->>S: sort by score, highest first
        S-->>P: send_json({"scores": [...top N...]})
    else invalid request or unreadable file
        S-->>P: send_json({"error": "..."})
    end
    deactivate S
    Note over P: Receive the reply with recv_json()
```

## Test programs
- `test_client.py` saves four scores, sends bad requests, and asks for the top 3. Run `python test_client.py top` after restarting the service to show the scores were kept.
- `performance_test.py` stores 1,000 scores and times the top-3 request against the 200 ms limit.
