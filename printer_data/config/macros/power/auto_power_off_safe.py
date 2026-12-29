#!/usr/bin/env python3
"""Clean auto power off, run by Klipper on the printer itself.

1. Start the Tapo plug's own countdown to OFF (the plug keeps time by itself).
2. Ask Moonraker to shut the Pi down cleanly.
If the countdown cannot be started, nothing is switched off.
If the shutdown request fails, the countdown is cancelled.
Modes: post-triggered, idle-triggered, test (starts and cancels a countdown only).
"""
import asyncio
import json
import sys
import time
from pathlib import Path
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path.home() / "tapo-p100"))
import tapo_p100 as tapo  # existing plug login and address

DELAY = 90  # default seconds before the plug switches off; printer.cfg can override
MIN_DELAY = 60  # the Pi needs this long to shut down safely
LOG = Path.home() / "printer_data/logs/auto_power_off.log"


def log(text):
    line = f"{time.strftime('%Y-%m-%d %H:%M:%S')} {text}"
    print(line, flush=True)
    with LOG.open("a") as out:
        out.write(line + "\n")


async def countdown(enable, delay):
    cred = json.loads(tapo.CONFIG.read_text())
    plug = await tapo.Discover.discover_single(tapo.HOST, **cred)
    try:
        await plug.update()
        if not plug.model.startswith("P100"):
            raise RuntimeError(f"Unexpected device model: {plug.model}")

        async def rules():
            reply = await plug.protocol.query({"get_countdown_rules": None})
            return reply["get_countdown_rules"]["rule_list"]

        rule = {"delay": delay, "remain": delay, "enable": enable,
                "desired_states": {"on": False}}
        current = await rules()
        if current:
            await plug.protocol.query(
                {"edit_countdown_rule": {"id": current[0]["id"], **rule}})
        else:
            await plug.protocol.query({"add_countdown_rule": rule})
        check = await rules()
        running = any(r["enable"] and r["remain"] > 0 for r in check)
        if running != enable:
            raise RuntimeError(f"Plug did not accept the countdown: {check}")
        return check
    finally:
        await plug.disconnect()


def plug_timer(enable, delay):
    for attempt in (1, 2, 3):
        try:
            return asyncio.run(asyncio.wait_for(countdown(enable, delay), 10))
        except Exception as exc:
            log(f"countdown attempt {attempt} failed: {type(exc).__name__}: {exc}")
            if attempt == 3:
                raise
            time.sleep(2)


def main():
    mode = sys.argv[1] if len(sys.argv) in (2, 3) else ""
    delay = max(MIN_DELAY, int(sys.argv[2])) if len(sys.argv) == 3 else DELAY
    if mode not in ("post-triggered", "idle-triggered", "test"):
        raise SystemExit("Expected post-triggered, idle-triggered or test")
    if mode == "test":
        log(f"test: armed {plug_timer(True, 600)}")
        log(f"test: cancelled {plug_timer(False, 600)}")
        return
    plug_timer(True, delay)
    log(f"{mode}: plug will switch off in {delay} s, shutting the Pi down")
    try:
        urlopen(Request("http://127.0.0.1:7125/machine/shutdown", data=b"",
                        method="POST"), timeout=10).read()
    except Exception as exc:
        log(f"Pi shutdown failed ({exc}), cancelling the countdown")
        plug_timer(False, delay)
        raise


if __name__ == "__main__":
    main()
