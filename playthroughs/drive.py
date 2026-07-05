#!/usr/bin/env python3
"""Send commands to a running --play REPL via its fifo and print new output.

Usage: drive.py <name> [command ...]
  Files used: <name>.fifo (stdin pipe), <name>.log (transcript), <name>.off (read offset)
  With no commands, just prints any new output since last call.
"""
import os, sys, time

base = os.path.dirname(os.path.abspath(__file__))
name = sys.argv[1]
fifo = os.path.join(base, name + ".fifo")
log = os.path.join(base, name + ".log")
off_file = os.path.join(base, name + ".off")
cmds = sys.argv[2:]

if cmds:
    fd = os.open(fifo, os.O_WRONLY)
    os.write(fd, ("\n".join(cmds) + "\n").encode())
    os.close(fd)

# wait until the log ends with a fresh prompt ("> ") and stops growing
deadline = time.time() + 15
last_size = -1
while time.time() < deadline:
    time.sleep(0.15)
    try:
        size = os.path.getsize(log)
    except OSError:
        continue
    if size == last_size:
        with open(log, "rb") as f:
            f.seek(max(0, size - 8))
            tail = f.read()
        if tail.rstrip(b"\n").endswith(b"> ") or b"days you gave yourself are spent" in open(log, "rb").read()[-4000:]:
            break
    last_size = size

start = 0
if os.path.exists(off_file):
    start = int(open(off_file).read().strip() or 0)
with open(log, "rb") as f:
    f.seek(start)
    new = f.read()
open(off_file, "w").write(str(start + len(new)))
sys.stdout.write(new.decode(errors="replace"))
