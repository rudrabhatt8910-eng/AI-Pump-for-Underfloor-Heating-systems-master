"""
run_all.py - Launches main.py + mock_simulator.py simultaneously
Just run: python run_all.py
"""
import subprocess
import sys
import time
import os

# Force unbuffered output for child processes
env = os.environ.copy()
env["PYTHONUNBUFFERED"] = "1"

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
PYTHON = sys.executable

print("=" * 60)
print("  AI Underfloor Heating - Full System Launcher")
print("=" * 60)
print()

# Step 1: Start main.py as a background subprocess
print("[Launcher] Starting AI server (main.py)...")
ai_cmd = [PYTHON, "-u", "main.py", "-model", "torch_dqn", "-env", "shtl1"] + sys.argv[1:]
ai_proc = subprocess.Popen(
    ai_cmd,
    cwd=PROJECT_DIR,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
    env=env
)

# Step 2: Wait until the server socket is ready
print("[Launcher] Waiting for server to be ready...")
ready = False
for _ in range(30):
    time.sleep(0.5)
    if ai_proc.poll() is not None:
        print("[Launcher] ERROR: main.py exited early!")
        sys.exit(1)
    # Try to read any output so far
    try:
        line = ai_proc.stdout.readline()
        if line:
            print(f"  [AI] {line.rstrip()}")
            if "Socket now listening" in line or "waiting" in line.lower():
                ready = True
                break
    except:
        pass

if not ready:
    time.sleep(2)  # give it a moment anyway

print("[Launcher] Server ready! Starting mock simulator...")
print()

# Step 3: Start mock_simulator as a background subprocess
steps = 10000
mock_proc = subprocess.Popen(
    [PYTHON, "-u", "mock_simulator.py", "--steps", str(steps)],
    cwd=PROJECT_DIR,
    stdout=subprocess.PIPE,
    stderr=subprocess.STDOUT,
    text=True,
    bufsize=1,
    env=env
)

# Step 4: Stream both outputs interleaved
import threading

def stream(proc, prefix):
    try:
        for line in proc.stdout:
            print(f"{prefix} {line.rstrip()}")
    except:
        pass

ai_thread   = threading.Thread(target=stream, args=(ai_proc,   "[AI]  "), daemon=True)
mock_thread = threading.Thread(target=stream, args=(mock_proc, "[Sim] "), daemon=True)
ai_thread.start()
mock_thread.start()

print("[Launcher] Both processes running. Press Ctrl+C to stop.\n")

try:
    mock_proc.wait()  # Wait for mock to finish
    print("\n[Launcher] Simulation complete. Stopping AI server...")
    ai_proc.terminate()
except KeyboardInterrupt:
    print("\n[Launcher] Interrupted. Stopping both processes...")
    ai_proc.terminate()
    mock_proc.terminate()

print("[Launcher] Done.")
