"""The language setting must reach HandBrake and MakeMKV, and leave the MakeMKV key alone.

  python3 .github/tests/language_test.py
"""
import io
import json
import os
import subprocess
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    snap, common = tmp / "snap", tmp / "common"
    conf = common / ".MakeMKV/settings.conf"
    for path, content in ((snap / "share/preset.json", (ROOT / "ansible/roles/rip_pipeline/files/4K Butter.json").read_text()),
                          (snap / "bin/HandBrakeCLI", "#!/bin/sh\nprintf '   x265_10bit\\n'\n"),
                          (snap / "makemkv/usr/bin/makemkvcon", "#!/bin/sh\necho started\n"),
                          (conf, '#\n# MakeMKV settings file\n#\n\napp_Key = "T-test"\nsdf_Stop = ""\n')):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
        path.chmod(0o755)
    env = {**os.environ, "SNAP": str(snap), "SNAP_REAL_HOME": str(tmp / "home"), "SNAP_USER_COMMON": str(common),
           "SNAP_USER_DATA": str(tmp / "data"), "PATH": "%s:%s" % (snap / "bin", os.environ["PATH"])}

    def choose(value, computer="en_US.UTF-8"):
        return subprocess.run([str(ROOT / "snap/local/ripeline"), "set", "language", value], capture_output=True, text=True,
                              env={**env, "LC_ALL": computer})

    def reached():
        preset = json.loads((common / ".config/rip-encode/preset.json").read_text())
        lines = conf.read_text().splitlines()
        assert 'app_Key = "T-test"' in lines and 'sdf_Stop = ""' in lines, lines
        rules = [l for l in lines if l.startswith("app_DefaultSelectionString")]
        assert len(rules) == 1 and "|audio)" in rules[0], rules  # else a disc without the language has no sound
        chosen = [l.split('"')[1] for l in lines if l.startswith("app_PreferredLanguage")]
        assert chosen == preset["PresetList"][0]["AudioLanguageList"], (chosen, preset["PresetList"][0]["AudioLanguageList"])
        return chosen

    for value, computer, code in (("auto", "en_US.UTF-8", "eng"), ("auto", "de_AT.UTF-8", "deu"), ("auto", "nn_NO.UTF-8", "nor"),
                                  ("auto", "C.UTF-8", "eng"), ("French", "en_US.UTF-8", "fra"), ("es", "en_US.UTF-8", "spa"),
                                  ("jpn", "en_US.UTF-8", "jpn")):
        r = choose(value, computer)
        assert r.returncode == 0, r.stderr
        assert reached() == [code], (value, computer, reached())
    r = choose("klingon")
    assert r.returncode and "It knows: English" in r.stderr, r
    assert reached() == ["jpn"]
    assert conf.stat().st_mode & 0o077 == 0, "others can read the key"

    # The launcher gives MakeMKV its rules, and still starts it when they are missing
    def launch():
        return subprocess.run(["sh", str(ROOT / "snap/local/makemkvcon")], capture_output=True, text=True,
                              env={**env, "HOME": str(common)}).stdout
    assert launch() == "started\n" and not (common / ".MakeMKV/default.mmcp.xml").exists()
    data = snap / "makemkv/usr/share/MakeMKV.dist/appdata.tar"
    data.parent.mkdir(parents=True)
    with tarfile.open(data, "w") as t:
        info = tarfile.TarInfo("default.mmcp.xml")
        info.size = 9
        t.addfile(info, io.BytesIO(b"<profile>"))
    assert launch() == "started\n" and (common / ".MakeMKV/default.mmcp.xml").read_text() == "<profile>"
    assert not list((common / ".MakeMKV").glob("profile.*"))
print("Language test passed")
