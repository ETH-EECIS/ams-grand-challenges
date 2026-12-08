#!/bin/bash
# >>> grading budget (uniform; continuous-reward floor -1.0) >>>
# Runs the verifier under a 3300 s (55 min) budget as a child subreaper so every spawned
# simulator stays in its process tree. On overrun or crash without a reward file, writes
# {"reward": -1.0} and reaps the tree so Harbor never records a rewardless FAILED run.
if [ -z "${AMS_GC_BUDGET_ACTIVE:-}" ] && [ -f "$0" ] && command -v python3 >/dev/null 2>&1; then
  ams_rc=0
  AMS_GC_BUDGET_ACTIVE=1 python3 - "$0" "$@" <<'AMS_GC_BUDGET_PY' || ams_rc=$?
import ctypes, json, os, signal, subprocess, sys, time
BUDGET_S, GRACE_S = 3300, 20
script, args = sys.argv[1], sys.argv[2:]
shell = "bash" if "bash" in open(script, "rb").readline().decode("utf-8", "replace") else "sh"
log_dir = os.environ.get("VERIFIER_LOG_DIR") or "/logs/verifier"
try:
    ctypes.CDLL(None, use_errno=True).prctl(36, 1, 0, 0, 0)  # PR_SET_CHILD_SUBREAPER
except Exception:
    pass

def tree():
    if not os.path.isdir("/proc"):
        return []
    kids = {}
    for d in os.listdir("/proc"):
        if d.isdigit():
            try:
                ppid = int(open("/proc/%s/stat" % d).read().rsplit(")", 1)[1].split()[1])
            except Exception:
                continue
            kids.setdefault(ppid, []).append(int(d))
    out, todo = [], [os.getpid()]
    while todo:
        for c in kids.get(todo.pop(), []):
            out.append(c)
            todo.append(c)
    return out

def kill_tree():
    for sig in (signal.SIGTERM, signal.SIGKILL):
        end = time.monotonic() + (GRACE_S if sig == signal.SIGTERM else 5)
        while True:
            pids = tree()
            for pid in pids:
                try:
                    os.kill(pid, sig)
                except Exception:
                    pass
            try:
                while os.waitpid(-1, os.WNOHANG)[0] > 0:
                    pass
            except ChildProcessError:
                pass
            if not pids or time.monotonic() > end:
                break
            time.sleep(0.5)

def write_floor(note):
    os.makedirs(log_dir, exist_ok=True)
    with open(os.path.join(log_dir, "reward.json"), "w") as f:
        f.write(json.dumps({"reward": -1.0}) + "\n")
    sys.stderr.write("grading budget: %s: reward -1.0\n" % note)

signal.signal(signal.SIGTERM, lambda *_: (kill_tree(), sys.exit(143)))
t0 = time.monotonic()
child = subprocess.Popen([shell, script] + args, stdin=subprocess.DEVNULL)
try:
    rc = child.wait(timeout=BUDGET_S)
except subprocess.TimeoutExpired:
    kill_tree()
    try:
        child.kill()
        child.wait(5)
    except Exception:
        pass
    write_floor("grading exceeded %d s" % BUDGET_S)
    sys.exit(0)
elapsed = time.monotonic() - t0
kill_tree()
code = 128 - rc if rc < 0 else rc
have = os.path.isfile(os.path.join(log_dir, "reward.json")) and os.path.getsize(os.path.join(log_dir, "reward.json")) > 0
if not have:
    write_floor("verifier exited with status %d after %d s without writing reward.json" % (code, elapsed))
sys.exit(code)
AMS_GC_BUDGET_PY
  exit "$ams_rc"
fi
# <<< grading budget <<<
set -euo pipefail
LOG_DIR="${VERIFIER_LOG_DIR:-/logs/verifier}"
mkdir -p "$LOG_DIR"
cd /tests && python3 /tests/grade.py /app/dut.sp "$LOG_DIR"
