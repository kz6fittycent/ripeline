"""The watcher must say when a music CD is in the drive, and stop saying it when the CD is gone.

  python3 .github/tests/drive_test.py
"""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(HOME=tmp, PATH="/usr/bin:/bin", CRIPPER=tmp + "/none")
    loader = importlib.machinery.SourceFileLoader("rip_auto", str(ROOT / "ansible/roles/rip_pipeline/files/bin/rip-auto"))
    auto = importlib.util.module_from_spec(importlib.util.spec_from_loader("rip_auto", loader))
    loader.exec_module(auto)
    auto.STATE.mkdir(parents=True, exist_ok=True)
    cd, film = ("cd", "", "12"), ("dvd", "SINTEL", "1")
    ripped, seen = [], []
    auto.gui_open = lambda: False
    auto.eject = lambda: None
    auto.rip = ripped.append
    auto.already_ripped = lambda _label: None
    auto.CRIPPER = None
    # What is in the drive at each look. The watcher looks twice at a disc it hasn't seen yet.
    looks = iter([None, cd, cd, cd, None, cd, cd, film, film, None])

    class Done(Exception):
        pass

    def media():
        try:
            return next(looks)
        except StopIteration:
            raise Done

    def sleep(seconds):
        if seconds == 10:  # the end of one round
            seen.append(auto.AUDIO_CD.exists())
    auto.media, auto.time.sleep = media, sleep
    auto.AUDIO_CD.touch()  # left over from last time
    try:
        auto.watch()
    except Done:
        pass
    print(seen, ripped)
    assert ripped == ["SINTEL"]
    assert not auto.AUDIO_CD.exists()
print("Drive test passed")
