"""Talks to `ripeline mcp` like an AI assistant does, in the new and the old way, with stand-ins for the slow programs."""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
tmp = Path(tempfile.mkdtemp())
snap, home, common = tmp / "snap", tmp / "home", tmp / "common"
state, encoded = common / ".local/state/rip-encode", home / "Videos/RipeLine/Encoded"
for d in (snap / "bin", snap / "share", state, encoded / "DVD_VIDEO", encoded / "SECRET"):
    d.mkdir(parents=True)
for name in ("ripeline", "ripeline-mcp"):
    shutil.copy(ROOT / "snap/local" / name, snap / "bin")
shutil.copy(ROOT / "ansible/roles/rip_pipeline/files/4K Butter.json", snap / "share/preset.json")


def script(name, body):
    (snap / "bin" / name).write_text(body)
    (snap / "bin" / name).chmod(0o755)


script("HandBrakeCLI", "#!/bin/sh\nprintf '   x265_10bit\\n'\n")
script("ffprobe", """#!/bin/sh
echo '{"format": {"duration": "6220.0"}, "chapters": [{}, {}], "streams": [{"codec_type": "video", "width": 720, "height": 480},
 {"codec_type": "audio", "tags": {"language": "eng"}}, {"codec_type": "subtitle"}]}'
""")
script("ffmpeg", '#!/bin/sh\necho "$@" >> "%s/ffmpeg"\nprintf picture\n' % tmp)
script("rip-name", """#!/bin/sh
case "$*" in
  "check Bulletproof Monk 2003 103.70") echo '{"name": "Bulletproof Monk (2003)", "why": ""}';;
  check*) echo '{"name": "", "why": "That film is 81 minutes long, and this video 104."}';;
  *) echo '{"films": [{"name": "Bulletproof Monk (2003)", "minutes": [104]}]}';;
esac
""")
# Files a disc like the real one: it stops waiting.
script("rip-encode", '#!/bin/sh\necho "$@" >> "%s/filed"\necho "{}" > "%s/held.json"\n' % (tmp, state))
(encoded / "DVD_VIDEO/A1_t00.mp4").write_text("x")
(encoded / "SECRET/private.mp4").write_text("x")
held = json.dumps({"DVD_VIDEO": "the disc has no real name"})
(state / "held.json").write_text(held)

env = dict(os.environ, SNAP=str(snap), SNAP_REAL_HOME=str(home), SNAP_USER_COMMON=str(common), SNAP_USER_DATA=str(tmp / "data"),
           LC_ALL="en_US.UTF-8", PATH="%s:%s" % (snap / "bin", os.environ["PATH"]))
server = subprocess.Popen([snap / "bin/ripeline", "mcp"], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
count = 0


def send(line):
    server.stdin.write(line + "\n")
    server.stdin.flush()


def ask(method, params=None, version="2026-07-28"):
    global count
    count += 1
    params = dict(params or {})
    if version:
        params["_meta"] = {"io.modelcontextprotocol/protocolVersion": version, "io.modelcontextprotocol/clientCapabilities": {}}
    send(json.dumps({"jsonrpc": "2.0", "id": count, "method": method, "params": params}))
    got = json.loads(server.stdout.readline())
    assert got["id"] == count, got
    return got


def use(name, /, **arguments):
    return ask("tools/call", {"name": name, "arguments": arguments})["result"]


# The new way: every message says its version
found = ask("server/discover")["result"]
assert found["resultType"] == "complete" and "2026-07-28" in found["supportedVersions"] and found["ttlMs"] and found["cacheScope"]
tools = ask("tools/list")["result"]["tools"]
assert [t["name"] for t in tools] == ["ripeline_status", "inspect_disc", "view_frames", "find_film", "name_film", "name_show",
                                      "set_sound_language"]
assert [t["name"] for t in tools if not t["annotations"]["readOnlyHint"]] == ["name_film", "name_show", "set_sound_language"]
assert ask("tools/list", version="1900-01-01")["error"]["code"] == -32022
assert ask("prompts/list")["error"]["code"] == -32601
# The old way: a handshake first. An old server answers the new question with an error, so must this one.
assert "error" in ask("server/discover", version=None)
assert ask("initialize", {"protocolVersion": "2025-06-18"}, version=None)["result"]["protocolVersion"] == "2025-06-18"
assert ask("initialize", {"protocolVersion": "1999-01-01"}, version=None)["result"]["protocolVersion"] == "2025-11-25"
send('{"jsonrpc": "2.0", "method": "notifications/initialized"}')  # gets no answer
old = ask("tools/list", version=None)["result"]
assert len(old["tools"]) == 7 and "resultType" not in old and ask("ping", version=None)["result"] == {}
send("nonsense")
assert json.loads(server.stdout.readline())["error"]["code"] == -32700

# Looking
assert use("ripeline_status")["structuredContent"]["held"][0]["disc"] == "DVD_VIDEO"
disc = use("inspect_disc", disc="DVD_VIDEO")["structuredContent"]
assert disc["videos"] == [{"video": "A1_t00", "minutes": 103.7, "picture": "720x480", "sound": ["eng"], "subtitles": ["unknown"], "chapters": 2}]
assert "/" not in json.dumps(disc)  # no folder names
frames = use("view_frames", disc="DVD_VIDEO", minutes=[1, -2])["content"]
assert [c["type"] for c in frames] == ["text", "image"] * 2 and frames[1]["data"] == "cGljdHVyZQ=="
assert ["-ss 60.00" in l or "-ss 6100.00" in l for l in (tmp / "ffmpeg").read_text().splitlines()] == [True, True]
assert use("find_film", disc="DVD_VIDEO", name="monk")["structuredContent"]["films"]

# The language of the sound: the one setting an assistant can change
assert use("ripeline_status")["structuredContent"]["sound"] == {"language": "English", "automatic": True}
assert use("set_sound_language", language="French")["structuredContent"] == {"language": "French", "automatic": False}
assert use("ripeline_status")["structuredContent"]["sound"]["language"] == "French"
got = use("set_sound_language", language="Klingon")
assert got["isError"] and "It knows: English" in got["content"][0]["text"], got
assert use("set_sound_language", language="--json")["isError"] and use("set_sound_language", language="")["isError"]
assert use("set_sound_language", language="auto")["structuredContent"]["automatic"]
saved = json.loads((common / ".config/ripeline.json").read_text())
assert (saved["language"], saved["quality"], saved["encoder"]) == ("auto", 20, "auto"), saved

# Only discs that wait, and only sensible questions
for name, arguments in (("inspect_disc", {"disc": "SECRET"}), ("view_frames", {"disc": "../Encoded/SECRET", "minutes": [1]}),
                        ("view_frames", {"disc": "DVD_VIDEO", "video": "../SECRET/private", "minutes": [1]}),
                        ("view_frames", {"disc": "DVD_VIDEO", "minutes": [1] * 7}), ("view_frames", {"disc": "DVD_VIDEO"}),
                        ("inspect_disc", {"disc": 5}), ("inspect_disc", {"disc": "DVD_VIDEO", "x": 1}),
                        ("name_film", {"disc": "DVD_VIDEO", "title": "../../x", "year": 2003}),
                        ("name_film", {"disc": "DVD_VIDEO", "title": "--x", "year": 2003}),
                        ("name_show", {"disc": "SECRET", "show": "X", "season": 1, "first_episode": 1})):
    assert use(name, **arguments)["isError"], (name, arguments)
assert ask("tools/call", {"name": "delete_disc"})["error"]["code"] == -32602
assert not (tmp / "filed").exists() and not (state / "suggestions.json").exists()


def suggestion():
    out = subprocess.run([snap / "bin/ripeline", "status", "--json"], env=env, capture_output=True, text=True, check=True).stdout
    return json.loads(out)["held"][0]["suggestion"]


# A name that doesn't fit waits for the user. One that fits is filed.
got = use("name_film", disc="DVD_VIDEO", title="Bulletproof", year=1996)["structuredContent"]
assert not got["filed"] and "81 minutes" in got["why"] and suggestion() == {"kind": "movie", "title": "Bulletproof", "year": 1996}
got = use("name_show", disc="DVD_VIDEO", show="Knight Rider", season=1, first_episode=5)["structuredContent"]
assert not got["filed"] and suggestion() == {"kind": "tv", "title": "Knight Rider", "season": 1, "first": 5}
assert not (tmp / "filed").exists()
got = use("name_film", disc="DVD_VIDEO", title="Bulletproof Monk", year=2003)
assert got["structuredContent"] == {"filed": True, "name": "Bulletproof Monk (2003)"}, got
assert (tmp / "filed").read_text() == "file DVD_VIDEO movie Bulletproof Monk (2003)\n"

server.stdin.close()
assert server.wait(10) == 0
shutil.rmtree(tmp)
print("MCP test passed")
