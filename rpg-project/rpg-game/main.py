import time

import services

BAG_SIZE = 8
TOP_SCORES_SHOWN = 5
ITEM_POINTS = 5   # score for every item you find
FOOTER = "Runs offline on your computer | No account needed | Scores stay on your computer"
ICONS = {"weapon": "[/]", "armor": "[#]", "potion": "[!]"}

CLASSES = {
    "1": {"name": "Warrior", "hp": 120, "atk": 12, "defense": 10, "desc": "Tough fighter."},
    "2": {"name": "Mage",    "hp": 80,  "atk": 16, "defense": 4,  "desc": "Powerful but fragile."},
    "3": {"name": "Rogue",   "hp": 95,  "atk": 13, "defense": 6,  "desc": "Balanced and quick."},
}

GOBLIN = {"name": "Goblin", "hp": 30, "atk": 14, "defense": 3, "points": 10}
WOLF = {"name": "Wolf", "hp": 40, "atk": 16, "defense": 4, "points": 15}
SKELETON = {"name": "Skeleton", "hp": 45, "atk": 18, "defense": 6, "points": 20}
GHOUL = {"name": "Ghoul", "hp": 55, "atk": 22, "defense": 5, "points": 25}

# Each zone has events. An event has some text, an optional monster to fight, and
# whether it can leave loot (the Loot Drop Generator service decides which item).
ZONES = {
    "1": {
        "name": "Dark Forest",
        "blurb": "Twisting trees, goblins and wolves.",
        "events": [
            {"text": "A goblin leaps out of the bushes!", "monster": GOBLIN, "loot": True},
            {"text": "A wolf snarls and lunges at you!", "monster": WOLF, "loot": False},
            {"text": "You find a hollow tree with something tucked inside.",
             "monster": None, "loot": True},
            {"text": "You stumble into an abandoned hunter's camp.",
             "monster": None, "loot": True},
            {"text": "Giant webs block your path. You cut through, but find nothing.",
             "monster": None, "loot": False},
        ],
    },
    "2": {
        "name": "Sunken Crypt",
        "blurb": "Damp halls, skeletons and old treasure.",
        "events": [
            {"text": "A skeleton guard rattles to life!", "monster": SKELETON, "loot": True},
            {"text": "A ghoul claws its way out of a coffin!", "monster": GHOUL, "loot": True},
            {"text": "You pry open a dusty chest.", "monster": None, "loot": True},
            {"text": "A cold draft blows through the hall. You find nothing but cobwebs.",
             "monster": None, "loot": False},
            {"text": "A ghostly whisper echoes, then fades. The room is empty.",
             "monster": None, "loot": False},
        ],
    },
}

###################################################################################################
                                 # The prompts asked to the player #


# prompting for user input, with error handling
# for every player choice
def ask(prompt, valid):
    while True:
        answer = input(prompt).strip().lower()
        if answer in valid:
            return answer
        print(f" Sorry. '{answer}' is not an option. Choose one of: {', '.join(valid)}")


# name asking and error handling
def ask_name():
    while True:
        name = input("Hero name (1-16 letters/numbers, or 0 to go back): ").strip()
        if name == "0":
            return None
        if 1 <= len(name) <= 16 and name.isalnum() and any(c.isalpha() for c in name):
            return name
        print("  Names need 1-16 letters or numbers (no spaces) and at least one letter.")


def ask_class():
    show_details = False
    while True:
        print("\n" * 5)
        print("\nStep 2 of 3: Choose a class")
        for key, c in CLASSES.items():
            line = f"  [{key}] {c['name']}"
            if show_details:
                line += f" - HP {c['hp']}, ATK {c['atk']}, DEF {c['defense']} | {c['desc']}"
            print(line)
        print("  [r] Not sure? Use the recommended class (Warrior)")
        print(f"  [d] {'Hide' if show_details else 'Show'} class details")
        print("  [0] Back")
        print("\n" * 5)
        choice = ask("> ", ["1", "2", "3", "r", "d", "0"])
        if choice == "d":
            show_details = not show_details
        elif choice == "0":
            return None
        elif choice == "r":
            return CLASSES["1"]
        else:
            return CLASSES[choice]


def ask_dashboard(game):
    print("\n" * 5)
    choice = ask("> ", ["1", "2", "3", "0"])
    if choice == "1":
        return "zone_select"
    if choice == "2":
        return "inventory"
    if choice == "3":
        return rest(game)
    return retire(game)


def rest(game):
    """Restore the hero to full health."""
    hero = game["hero"]
    hero["hp"] = hero["max_hp"]
    print(f"\n  You rest at camp. HP restored to {hero['hp']}/{hero['max_hp']}.")
    return "dashboard"


def retire(game):
    """Ask first, then save the score and go back to the title screen."""
    print(f"\nRetire this hero? Your score ({game['score']}) will be saved to the high score")
    print("board, and your hero and items will be lost.")
    print("  [y] Yes, retire and save my score   [n] No, stay here")
    if ask("> ", ["y", "n"]) == "n":
        return "dashboard"
    save_final_score(game)
    return "title"


###################################################################################################
                       # Talking to the microservices (see services.py) #


def show_service_error(error):
    print(f"\n  ! {error}")
    print("  Start that service (see README.md) and try again.")


def save_final_score(game):
    """Send the hero's final score to the Highscore Keeper."""
    try:
        services.save_score(game["hero"]["name"], game["score"])
        print(f"  Score {game['score']} saved to the high score board.")
    except services.ServiceError as error:
        print("  Your score could not be saved.")
        show_service_error(error)


def print_top_scores():
    """Show the best scores from the Highscore Keeper."""
    try:
        scores = services.top_scores(TOP_SCORES_SHOWN)
    except services.ServiceError as error:
        show_service_error(error)
        return
    if not scores:
        print("  No scores yet. Finish a run to set the first one!")
    for rank, entry in enumerate(scores, start=1):
        print(f"  {rank}. {entry['name']:<16} {entry['score']:>6}")


def resolve_fight(hero, monster):
    """Work out a fight using the Damage Calculator. The hero strikes first each round."""
    hero_hit = services.damage(hero["atk"], monster["defense"])
    monster_hit = services.damage(monster["atk"], hero["defense"])
    rounds = -(-monster["hp"] // hero_hit)       # hits needed to win, rounded up
    raw_damage = monster_hit * (rounds - 1)      # the monster only strikes before it falls
    return {"hero_hit": hero_hit, "monster_hit": monster_hit, "rounds": rounds,
            "won": hero["hp"] > raw_damage, "hp_lost": min(raw_damage, hero["hp"])}


def fetch_loot(game, zone, plan):
    """Ask the Loot Drop Generator for an item, unless the bag is already full."""
    if len(game["inventory"]) >= BAG_SIZE:
        plan["bag_full"] = True
    else:
        plan["loot"] = services.loot_for_zone(zone["name"])


def plan_event(game, zone):
    """Ask the services what happens. Nothing in the game changes yet, so if a
    service is down the player is left exactly where they were."""
    event = services.random_choice(zone["events"])
    plan = {"text": event["text"], "monster": event["monster"], "fight": None,
            "loot": None, "bag_full": False}
    if event["monster"] is not None:
        plan["fight"] = resolve_fight(game["hero"], event["monster"])
    if event["loot"] and (plan["fight"] is None or plan["fight"]["won"]):
        fetch_loot(game, zone, plan)
    return plan


def apply_plan(game, plan):
    """Now that every service answered, update the hero, score and bag."""
    if plan["fight"] is not None:
        game["hero"]["hp"] -= plan["fight"]["hp_lost"]
        if plan["fight"]["won"]:
            game["score"] += plan["monster"]["points"]
    if plan["loot"] is not None:
        game["inventory"].append(plan["loot"])
        game["score"] += ITEM_POINTS


###################################################################################################
                            # The Screens that the player will see #


# the title of the game as
# well as the choices for the user
def title_screen():
    print("\n" * 5)
    print("=" * 60)
    print("                 _____   _____    ____    ")
    print("                |     \\  |    \\  /    \\   ")
    print("                |  D  |  |  D | /  --__|  ")
    print("                | __  /  |  __/ | |  ___  ")
    print("                | | \\ \\  | |    | | |_ |  ")
    print("                | |  \\ \\ | |    \\ \\__/ /   ")
    print("                |_|  |_| |_|     \\____/    ")
    print("=" * 60)
    print("   Create a hero, fight monsters, collect loot, and set a high score.")
    print()
    print("[1] New Game      - create a hero and start exploring")
    print("[2] High Scores   - see the best runs")
    print("[0] Quit          - close the game")
    print()
    print(FOOTER)
    print("\n" * 3)
    choice = ask("> ", ["1", "2", "0"])
    return {"1": "create_hero", "2": "high_scores", "0": "quit"}[choice]


def high_scores_screen():
    print("\n" * 5)
    print("=== HIGH SCORES ===")
    print_top_scores()
    print()
    print(" [0] Back to title")
    print("\n" * 3)
    ask("> ", ["0"])
    return "title"


def create_hero_screen(game):
    print("\n" * 5)
    print("\n=== CREATE YOUR HERO ===")
    print("Steps: 1. Name your hero    2. Choose a class    3. Start your adventure")
    step = 1
    while True:
        if step == 1:
            print("\nStep 1 of 3: Name your hero")
            print("\n" * 5)
            name = ask_name()
            if name is None:
                return "title"
            step = 2

        elif step == 2:
            cls = ask_class()
            step = 1 if cls is None else 3

        else:
            print("\n" * 5)
            print(f"\nStep 3 of 3: Start your adventure as {name} the {cls['name']}?")
            print("  [y] Yes, start  [n] No, go back")
            print("\n" * 5)
            if ask("> ", ["y", "n"]) == "y":
                game["hero"] = {
                    "name": name, "class": cls["name"], "level": 1,
                    "hp": cls["hp"], "max_hp": cls["hp"],
                    "atk": cls["atk"], "defense": cls["defense"],
                }
                game["inventory"] = []
                game["score"] = 0
                return "dashboard"
            step = 2


def dashboard_screen(game):
    h = game["hero"]
    print("\n" * 5)
    print("=== DASHBOARD ===")
    print("+" + "-" * 38 + "+")
    line1 = f"{h['name']} the {h['class']}   Lv {h['level']}"
    line2 = f"HP {h['hp']}/{h['max_hp']}   ATK {h['atk']}   DEF {h['defense']}"
    line3 = f"Bag: {len(game['inventory'])}/{BAG_SIZE} items   Score: {game['score']}"
    for line in (line1, line2, line3):
        print(f"| {line:<36} |")
    print("+" + "-" * 38 + "+")
    print()
    print(" [1] Explore    - visit a zone to fight monsters and find loot")
    print(" [2] Inventory  - view and sort the items you have found")
    print(" [3] Rest       - restore your HP to full (free)")
    print(" [0] Retire     - save your score and leave this hero (asks you first)")
    print()
    print(FOOTER)
    return ask_dashboard(game)


def zone_select_screen(game):
    print("\n" * 5)
    print("=== CHOOSE A ZONE ===")
    for key, z in ZONES.items():
        print(f" [{key}] {z['name']:<13} {z['blurb']}")
    print(" [r] Random zone - can't decide? Let the game pick")
    print(" [0] Back")
    print()
    print("Cost: free, but monsters can hurt you. Rest on the dashboard to heal.")
    print("\n" * 3)
    choice = ask("> ", list(ZONES.keys()) + ["r", "0"])
    if choice == "0":
        return "dashboard"
    if choice == "r":
        try:
            choice = services.random_choice(list(ZONES.keys()))
        except services.ServiceError as error:
            show_service_error(error)
            return "dashboard"
    game["zone"] = choice
    return "explore"


def print_fight_result(fight, monster):
    if fight["won"]:
        print(f"  You defeated the {monster['name']} and lost {fight['hp_lost']} HP. "
              f"(+{monster['points']} points)")
    else:
        print(f"  The {monster['name']} defeated you!")


def print_fight(plan, show_details):
    fight, monster = plan["fight"], plan["monster"]
    if fight is None:
        return
    print(f"  Fight: {monster['name']} (HP {monster['hp']}, ATK {monster['atk']}, "
          f"DEF {monster['defense']})")
    print_fight_result(fight, monster)
    if show_details:
        print(f"    You hit for {fight['hero_hit']} per round, it hits for "
              f"{fight['monster_hit']}. Rounds: {fight['rounds']}")


def print_loot(plan, show_details):
    if plan["loot"] is not None:
        item = plan["loot"]
        print(f"  You found: {ICONS.get(item['type'], '[?]')} {item['name']}!")
        if show_details:
            print(f"    Type: {item['type']}   Note: {item['description']}")
    elif plan["bag_full"]:
        print("  Your bag is full, so you had to leave the item behind.")
    elif plan["fight"] is None or plan["fight"]["won"]:
        print("  You found nothing this time.")


def print_log(zone, plan, show_details, game):
    print("\n" * 5)
    print(f"=== EXPLORATION LOG: {zone['name']} ===")
    print(f"  {plan['text']}")
    print_fight(plan, show_details)
    print_loot(plan, show_details)
    hero = game["hero"]
    print(f"  HP {hero['hp']}/{hero['max_hp']}   Score {game['score']}")


def exploration_screen(game):
    zone = ZONES[game["zone"]]
    show_details = False
    plan = None
    elapsed = 0.0
    while True:
        if plan is None:
            start = time.perf_counter()
            try:
                plan = plan_event(game, zone)
            except services.ServiceError as error:
                show_service_error(error)
                return "dashboard"
            apply_plan(game, plan)
            print_log(zone, plan, show_details, game)
            elapsed = time.perf_counter() - start
        else:
            print_log(zone, plan, show_details, game)
        print(f"\n  (log shown in {elapsed * 1000:.2f} ms - limit is 500 ms)")
        if game["hero"]["hp"] <= 0:
            return "game_over"
        print()
        print(" [1] Explore again")
        print(" [2] Inventory")
        print(f" [d] {'Hide' if show_details else 'Show'} log details")
        print(" [0] Back to dashboard")
        print("\n" * 3)
        choice = ask("> ", ["1", "2", "d", "0"])
        if choice == "1":
            plan = None
        elif choice == "2":
            return "inventory"
        elif choice == "d":
            show_details = not show_details
        else:
            return "dashboard"


def game_over_screen(game):
    print("\n" * 5)
    print("=== GAME OVER ===")
    print(f"  {game['hero']['name']} has fallen. Final score: {game['score']}")
    save_final_score(game)
    print("\n  Top scores:")
    print_top_scores()
    print()
    print(" [0] Back to title")
    print("\n" * 3)
    ask("> ", ["0"])
    return "title"


def draw_grid(items):
    cols, rows = 4, BAG_SIZE // 4
    border = "+" + ("-" * 18 + "+") * cols
    print(border)
    for r in range(rows):
        cells = []
        for c in range(cols):
            i = r * cols + c
            if i < len(items):
                text = f" {ICONS.get(items[i]['type'], '[?]')} {items[i]['name']}"
            else:
                text = " (empty)"
            cells.append(f"{text:<18}")
        print("|" + "|".join(cells) + "|")
        print(border)


def inventory_screen(game):
    sort_by = None
    show_details = False
    while True:
        items = list(game["inventory"])  # a copy, so sorting never changes the real bag
        if sort_by == "name":
            items.sort(key=lambda i: i["name"])
        elif sort_by == "type":
            items.sort(key=lambda i: (i["type"], i["name"]))
        print("\n" * 5)
        print(f"=== INVENTORY ({len(items)}/{BAG_SIZE}) ===")
        draw_grid(items)
        if not items:
            print("Your bag is empty. Go explore to find items!")
        if show_details:
            for it in items:
                icon = ICONS.get(it["type"], "[?]")
                print(f"  {icon} {it['name']:<14} {it['type']:<7} {it['description']}")
        order = sort_by if sort_by else "found order"
        print()
        print(f" [s] Sort items (now: {order}) - cycles name, type, found order")
        print(f" [d] {'Hide' if show_details else 'Show'} item details")
        print(" [0] Back to dashboard")
        print("\n" * 3)
        choice = ask("> ", ["s", "d", "0"])
        if choice == "s":
            sort_by = {None: "name", "name": "type", "type": None}[sort_by]
        elif choice == "d":
            show_details = not show_details
        else:
            return "dashboard"


###################################################################################################


def main():
    game = {"hero": None, "inventory": [], "zone": None, "score": 0}
    screen = "title"
    try:
        while screen != "quit":
            if screen == "title":
                screen = title_screen()
            elif screen == "high_scores":
                screen = high_scores_screen()
            elif screen == "create_hero":
                screen = create_hero_screen(game)
            elif screen == "dashboard":
                screen = dashboard_screen(game)
            elif screen == "zone_select":
                screen = zone_select_screen(game)
            elif screen == "explore":
                screen = exploration_screen(game)
            elif screen == "game_over":
                screen = game_over_screen(game)
            elif screen == "inventory":
                screen = inventory_screen(game)
    except (KeyboardInterrupt, EOFError):  # Ctrl+C or end of input: leave without a traceback
        print()
    print("Goodbye!")


if __name__ == "__main__":
    main()
