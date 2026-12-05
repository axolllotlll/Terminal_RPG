# Retro RPG (terminal)

A terminal RPG: create a hero, explore zones, fight monsters, collect loot, and set a high score.
Everything is controlled by typing a number or letter and pressing Enter.

## Microservices the game calls
The game is the Main Program. It calls four microservices (all ZeroMQ REQ/REP with JSON; see each service's README for its contract). The client code is in `services.py`.

| Service | Port | What the game uses it for |
|---|---|---|
| Random Number | 5556 | Choosing the random event when you explore, and the "random zone" option |
| Loot Drop Generator | 5557 | Deciding which item you find |
| Damage Calculator | 5558 | Working out how much damage each hit does in a fight |
| Highscore Keeper | 5559 | Saving your score when you retire or die, and the High Scores screen |

If a service is not running, the game shows a message naming it and carries on instead of crashing.

## How to run
1. Install the library: `pip install pyzmq` (on Arch: `sudo pacman -S python-pyzmq`).
2. Start the four services. Either run `bash start_services.sh` from the project folder, or start each service in its own terminal (`python rng_service.py`, `python loot_service.py`, `python damage_service.py`, `python highscore_service.py`).
3. In another terminal: `python3 rpg-game/main.py`

## How scoring works
Defeating a monster gives its points (Goblin 10, Wolf 15, Skeleton 20, Ghoul 25) and each item you find is worth 5. Your score is saved when you retire your hero from the dashboard or when you are defeated.
