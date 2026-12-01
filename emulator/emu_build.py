"""Збірка build/libemu.so, коли змінилась прошивка. Без tkinter — щоб веб-емулятор працював і там, де Tk нема."""
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "build", "libemu.so")
SRC = [os.path.join(HERE, "..", "src", "main.cpp"), os.path.join(HERE, "..", "src", "web_page.h"),
       os.path.join(HERE, "emu.cpp"), os.path.join(HERE, "shim", "emu_hal.h")]


def build_if_needed():
    stale = not os.path.exists(LIB) or any(os.path.getmtime(s) > os.path.getmtime(LIB) for s in SRC if os.path.exists(s))
    if stale:
        print("Збираю емулятор (прошивка змінилась)...")
        r = subprocess.run(["bash", os.path.join(HERE, "build.sh")])
        if r.returncode:
            sys.exit("Збірка не вдалась")
