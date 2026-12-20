"""
Mock Simulator for AI Underfloor Heating System
================================================
Replaces the MATLAB/Simulink environment so the AI can train without MATLAB.

How it works:
  - Connects to Python's TCP server as a client (just like Simulink would)
  - Sends fake room/temperature data on port 50001
  - Receives actions from the AI on port 50000
  - Simulates realistic heating physics (temperature slowly rises/falls)

Usage:
  Terminal 1:  python main.py -model torch_dqn -env shtl1
  Terminal 2:  python mock_simulator.py

Environments supported: shtl1
"""

import socket
import struct
import array
import time
import argparse
import random

# Configuration
SEND_HOST = 'localhost'
SEND_PORT = 50000   # Python listens here for ACTIONS  -> we READ from it
RECV_HOST = 'localhost'
RECV_PORT = 50001   # Python listens here for STATE    -> we SEND to it

STEP_DELAY = 0.12   # seconds between steps

# Action to Tmix mapping (actions 1-3 for shtl1)
TMIX_MAP = {
    1: 20.0,   # cool down
    2: 30.0,   # neutral
    3: 44.0,   # heat up
}

class HeatingSimulator:
    def __init__(self):
        self.T1      = 15.0
        self.T2      = 15.0
        self.T3      = 15.0
        self.T4      = 15.0
        self.Tmix    = 20.0
        self.Treturn = 14.0
        self.ambient     = 10.0
        self.heat_coeff  = 0.002
        self.cool_coeff  = 0.001
        self.noise_std   = 0.01

    def step(self, action):
        self.Tmix = TMIX_MAP.get(action, 30.0)
        heat_gain  = self.heat_coeff * max(0, self.Tmix - self.T1)
        heat_loss  = self.cool_coeff * (self.T1 - self.ambient)
        noise = random.gauss(0, self.noise_std)
        self.T1 = round(self.T1 + heat_gain - heat_loss + noise, 4)
        self.T1 = max(10.0, min(35.0, self.T1))
        self.Treturn = round(self.T1 - 1.5 + random.gauss(0, 0.05), 4)
        return self.get_state()

    def get_state(self):
        return [self.T1, self.T2, self.T3, self.T4, self.Tmix, self.Treturn]


def connect_to_server(host, port, label, retries=30, delay=1.0):
    for attempt in range(1, retries + 1):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.connect((host, port))
            print(f"[Mock] Connected to {label} port {port}")
            return s
        except ConnectionRefusedError:
            print(f"[Mock] Waiting for Python server on port {port}... ({attempt}/{retries})")
            time.sleep(delay)
    raise RuntimeError(f"[Mock] Could not connect to port {port} after {retries} attempts.")


def send_state(sock, state):
    data = array.array('d', state)
    sock.sendall(data.tobytes())


def receive_action(sock):
    raw = sock.recv(4)
    if not raw:
        return None
    return struct.unpack("I", raw)[0]


def main():
    parser = argparse.ArgumentParser(description="Mock Simulink for Underfloor Heating AI")
    parser.add_argument('--steps', type=int, default=5000, help='Number of simulation steps (default: 5000)')
    args = parser.parse_args()

    print("=" * 60)
    print("  Mock Underfloor Heating Simulator (SHTL1)")
    print("  Target room temperature: 22C")
    print(f"  Running for {args.steps} steps")
    print("=" * 60)
    print()
    print("[Mock] Start 'python main.py -model torch_dqn -env shtl1'")
    print("[Mock] in another terminal first, then run this script.")
    print()

    send_sock = connect_to_server(SEND_HOST, SEND_PORT, "ACTION")
    recv_sock = connect_to_server(RECV_HOST, RECV_PORT, "STATE")

    sim = HeatingSimulator()
    action = 2

    print()
    print(f"{'Step':>6} | {'T1 (C)':>8} | {'Tmix':>6} | {'Action':>6} | Status")
    print("-" * 55)

    for step in range(1, args.steps + 1):
        state = sim.get_state()
        try:
            send_state(recv_sock, state)
        except Exception as e:
            print(f"[Mock] Error sending state: {e}")
            break

        try:
            action_raw = receive_action(send_sock)
            if action_raw is None:
                print("[Mock] Connection closed by Python server.")
                break
            action = action_raw
        except Exception as e:
            print(f"[Mock] Error receiving action: {e}")
            break

        state = sim.step(action)
        T1 = state[0]
        Tmix = state[4]

        if abs(T1 - 22.0) < 0.5:
            status = "ON TARGET"
        elif T1 < 22.0:
            status = "Heating..."
        else:
            status = "Too hot"

        if step % 10 == 0 or step == 1:
            print(f"{step:>6} | {T1:>8.3f} | {Tmix:>6.1f} | {action:>6} | {status}")

        time.sleep(STEP_DELAY)

    print()
    print("[Mock] Simulation complete.")
    send_sock.close()
    recv_sock.close()


if __name__ == "__main__":
    main()
