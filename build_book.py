import json, os, re, sys
import chess

MAX_GAMES = int(os.getenv("GAMES") or 200000)
LOW = int(os.getenv("MIN_ELO") or 1600)
HIGH = int(os.getenv("MAX_ELO") or 2200)
PLIES = 30
RESULT = {"1-0": 0, "1/2-1/2": 1, "0-1": 2}

book, tags, used = {}, {}, 0
for line in sys.stdin:
    if line.startswith("["):
        name, _, value = line[1:].partition(" ")
        tags[name] = value.strip().strip(']').strip('"')
        continue
    if not line.startswith("1."):
        continue
    game, tags = tags, {}
    event = game.get("Event", "")
    result = RESULT.get(game.get("Result"))
    if result is None or ("Blitz" not in event and "Rapid" not in event):
        continue
    try:
        if not all(LOW <= int(game[k]) <= HIGH for k in ("WhiteElo", "BlackElo")):
            continue
    except (KeyError, ValueError):
        continue
    text = re.sub(r"\{[^}]*\}|\d+\.+", " ", line)
    board = chess.Board()
    for token in text.split()[:PLIES]:
        san = token.rstrip("?!")
        key = " ".join(board.fen().split()[:3])
        try:
            board.push_san(san)
        except ValueError:
            break
        counts = book.setdefault(key, {}).setdefault(san, [0, 0, 0])
        counts[result] += 1
    used += 1
    if used % 10000 == 0:
        print(used, "games", flush=True)
    if used >= MAX_GAMES:
        break

if not used:
    sys.exit("No games read. Check the month.")

minimum = 5
while True:
    small = {k: m for k, v in book.items()
             if (m := {s: c for s, c in v.items() if sum(c) >= minimum})}
    data = json.dumps(small, separators=(",", ":"))
    if len(data) < 90_000_000:
        break
    minimum *= 2
with open("book.json", "w") as f:
    f.write(data)
print(f"Done: {used} games, {len(small)} positions")
