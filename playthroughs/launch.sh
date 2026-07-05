#!/bin/bash
# launch.sh <name> <seed> <days> [--job "trade"]
# Starts a --play game reading from <name>.fifo, transcript to <name>.log.
# A background holder keeps the fifo's write end open for the game's life,
# so the REPL never sees EOF between drive.py calls.
set -e
base="$(cd "$(dirname "$0")" && pwd)"
name="$1"; seed="$2"; days="$3"; shift 3
fifo="$base/$name.fifo"; log="$base/$name.log"; off="$base/$name.off"
rm -f "$fifo" "$log" "$off"
mkfifo "$fifo"
# holder: keeps a writer attached so the fifo never EOFs
tail -f /dev/null > "$fifo" &
echo "$!" > "$base/$name.holder"
# the game (reader)
cd "$base/../phase0"
nohup python3 sim.py "$seed" "$days" --mystery --play "$@" < "$fifo" > "$log" 2>&1 &
echo "$!" > "$base/$name.pid"
sleep 2
echo "launched $name (seed $seed, $days days) pid=$(cat "$base/$name.pid") holder=$(cat "$base/$name.holder")"
