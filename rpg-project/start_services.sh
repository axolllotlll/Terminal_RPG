#!/usr/bin/env bash
# Starts the four microservices the RPG calls, each in the background.
# Press Ctrl+C to stop all of them.
#
# Expected folder layout (edit the paths below if yours is different):
#   random-number-service/rng_service.py       (port 5556)
#   loot-drop-generator/loot_service.py        (port 5557)
#   damage-calculator/damage_service.py        (port 5558)
#   highscore-keeper/highscore_service.py      (port 5559)
#   rpg-game/main.py                           (the game)

cd "$(dirname "$0")" || exit 1

# `cd` first so each service finds its own files (the Highscore Keeper saves
# highscores.json in its own folder). `exec` makes the background job the Python
# process itself, so Ctrl+C below can stop it cleanly.
(cd random-number-service && exec python3 rng_service.py) &
(cd loot-drop-generator && exec python3 loot_service.py) &
(cd damage-calculator && exec python3 damage_service.py) &
(cd highscore-keeper && exec python3 highscore_service.py) &

trap 'kill $(jobs -p) 2>/dev/null' EXIT
echo "All four services started. Run the game in another terminal: python3 rpg-game/main.py"
wait
