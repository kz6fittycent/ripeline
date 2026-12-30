"""Opens every screen of the window with invented discs, checks what it shows and
which commands it runs, and saves a picture of each one.

  xvfb-run dbus-run-session python3 .github/tests/gui_test.py [PICTURES_FOLDER]
"""
import fcntl
import importlib.machinery
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import time
import traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
pictures = Path(sys.argv[1]) if len(sys.argv) > 1 else None
tmp = Path(tempfile.mkdtemp())
snap, home, common = tmp / "snap", tmp / "home", tmp / "common"
state, base = common / ".local/state/rip-encode", home / "Videos/RipeLine"


def put(path, content="", mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    path.chmod(mode)


shutil.copytree(ROOT / "assets/icon", snap / "share/icons/hicolor/256x256/apps",
                ignore=lambda _d, names: [n for n in names if n != "ripeline-256.png"])
icons = snap / "share/icons/hicolor/256x256/apps"
(icons / "ripeline-256.png").rename(icons / "io.github.kz6fittycent.ripeline.png")
put(snap / "share/preset.json", (ROOT / "ansible/roles/rip_pipeline/files/4K Butter.json").read_text())
put(snap / "bin/HandBrakeCLI", "#!/bin/sh\nprintf '   x265_10bit\\n   nvenc_h265_10bit\\n'\n", 0o755)
# Writes down what it was asked, then lets the real command answer the questions.
put(tmp / "ripeline", '#!/bin/sh\necho "$@" >> "%s/calls"\ncase "$*" in *--json) exec "%s" "$@";; esac\n'
    % (tmp, ROOT / "snap/local/ripeline"), 0o755)

put(base / "Rips/BIG_BUCK_BUNNY/.ripping", '{"bytes": 6400000000}')
put(base / "Rips/BIG_BUCK_BUNNY/B1_t00.mkv")
os.truncate(base / "Rips/BIG_BUCK_BUNNY/B1_t00.mkv", 2_700_000_000)  # sparse
put(base / "Rips/SINTEL/A1_t00.mkv")
put(base / "Encoded/TEARS_OF_STEEL/C1_t00.mp4.part")
put(state / "logs/20261229-190000-C1_t00.log", "Encoding: task 1 of 1, 41.20 % (92.1 fps, avg 90.0 fps, ETA 00h23m10s)\r")
put(state / "held.json", json.dumps({"DVD_VIDEO": "the disc has no real name", "ELEPHANTS_DREAM": "name taken: Elephants Dream (2006).mp4"}))
put(state / "suggestions.json", json.dumps({"DVD_VIDEO": {"kind": "tv", "title": "Pioneer One", "season": 1, "first": 3}}))
put(state / "failed.tsv", "%s\t1798572618\tHandBrakeCLI exit 3\n" % (base / "Rips/COSMOS_LAUNDROMAT/A1.mkv"))
put(state / "published.tsv", "SPRING\tx\t%s\t1798000000\tkept\nCAMINANDES\tx\t%s\t%d\tkept\n" % (
    base / "Library/Spring (2019).mp4", base / "Library/Caminandes & Co (2013).mp4", time.time()))

os.environ.update(SNAP=str(snap), SNAP_REAL_HOME=str(home), SNAP_USER_COMMON=str(common), SNAP_USER_DATA=str(tmp / "data"),
                  RIPELINE_COMMAND=str(tmp / "ripeline"), GTK_A11Y="none", PATH="%s:%s" % (snap / "bin", os.environ["PATH"]))
os.environ["LC_ALL"] = "C.UTF-8"  # not the language of whoever runs this
os.environ.setdefault("GSK_RENDERER", "cairo")
os.environ["GDK_BACKEND"] = "x11"  # Xvfb's screen, never the desktop of whoever runs this
loader = importlib.machinery.SourceFileLoader("ripeline_gui", str(ROOT / "gui/ripeline-gui"))
gui = importlib.util.module_from_spec(importlib.util.spec_from_loader("ripeline_gui", loader))
loader.exec_module(gui)
from gi.repository import GLib, Gtk

result = 1
app = gui.App()


def picture(name):
    """Save what the window last drew. One lasting paintable: a new one is empty until the next frame."""
    if not pictures:
        return
    w = app.window
    pictures.mkdir(parents=True, exist_ok=True)
    s = Gtk.Snapshot()
    app.paintable.snapshot(s, w.get_width(), w.get_height())
    w.get_renderer().render_texture(s.to_node(), None).save_to_png(str(pictures / (name + ".png")))


def calls():
    return (tmp / "calls").read_text().splitlines()


def titles(section):
    return [r.get_title() for r in section.rows]


def dialog():
    return app.window.get_visible_dialog()


def story():
    """Yield a number to wait that many milliseconds, or a check to wait until it is true."""
    app.paintable = Gtk.WidgetPaintable.new(app.window)
    yield lambda: app.window.progress and app.window.setup.get_revealed()
    yield 600  # animations
    w = app.window
    picture("now")
    assert {(k[0], k[1]) for k in w.progress} == {("copy", "BIG_BUCK_BUNNY"), ("convert", "TEARS_OF_STEEL")}, w.progress
    assert w.progress["convert", "TEARS_OF_STEEL"].detail.get_label() == "41%, about 23 min left"
    assert titles(w.waiting) == ["Sintel"]
    assert not w.watch.get_active() and w.setup.get_revealed()

    # The same screen when everything is set up and the watcher runs: the picture for the README
    with open(state / "ripeline.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        lock.write(str(os.getpid()))
        lock.flush()
        yield lambda: w.watch.get_active()
        w.set_missing([])
        yield 600
        picture("now-ready")
        assert not w.music.get_revealed()
        put(state / "audio-cd.ignored")  # a music CD, while a film is being converted
        yield lambda: w.music.get_revealed()
        yield 600
        picture("music-cd-busy")
        (state / "audio-cd.ignored").unlink()
        yield lambda: not w.music.get_revealed()
    yield lambda: not w.watch.get_active()

    w.stack.set_visible_child_name("needs")
    yield 600
    picture("needs-you")
    assert w.needs.get_badge_number() == 3
    assert titles(w.held) == ["DVD_VIDEO", "ELEPHANTS_DREAM"]

    d = gui.NameDialog(w, "ELEPHANTS_DREAM", "Which film is it?")
    d.present(w)
    yield 800
    picture("name")
    assert d.get_height() > 300, "the dialog is squashed: %d" % d.get_height()
    assert d.name.get_text() == "Elephants Dream" and not d.save.get_sensitive()
    for bad in ("20", "abcd", "3006"):
        d.year.set_text(bad)
        assert not d.save.get_sensitive(), bad
    d.year.set_text("2006")
    assert d.save.get_sensitive()
    d.apply()
    yield lambda: "file ELEPHANTS_DREAM movie Elephants Dream (2006)" in calls()

    d = gui.NameDialog(w, "RED", "Which film is this?", ["RED (2010)", "Three Colors - Red (1994)", "Red Dawn (1984)"])
    d.present(w)
    yield 800
    picture("guesses")
    assert (d.name.get_text(), d.year.get_text()) == ("RED", "2010") and d.save.get_sensitive()
    d.take("Three Colors - Red (1994)")
    d.apply()
    yield lambda: "file RED movie Three Colors - Red (1994)" in calls()

    # What an AI assistant suggested is filled in, and only saved when the user says so
    assert "Pioneer One, season 1, from episode 3" in w.held.rows[0].get_subtitle()
    d = gui.NameDialog(w, "DVD_VIDEO", "", suggestion={"kind": "tv", "title": "Pioneer One", "season": 1, "first": 3})
    assert (d.name.get_text(), d.season.get_value(), d.first.get_value(), d.kind.get_selected()) == ("Pioneer One", 1, 3, 1)
    d = gui.NameDialog(w, "PLANET_S2", "")
    d.present(w)
    d.kind.set_selected(1)
    d.name.set_text("Planet")
    d.season.set_value(2)
    d.first.set_value(5)
    yield 600
    d.apply()
    yield lambda: "file PLANET_S2 tv Planet 2 5" in calls()

    w.stack.set_visible_child_name("finished")
    yield 600
    picture("finished")
    assert titles(w.finished) == ["Caminandes &amp; Co (2013)", "Spring (2019)"], titles(w.finished)

    app.setup()
    yield lambda: dialog() and len(dialog().rows) > 4
    yield 600
    picture("setup")
    assert len(dialog().commands) >= 4 and dialog().copy_all.get_visible()
    dialog().force_close()
    yield 500

    app.settings()
    yield lambda: isinstance(dialog(), gui.SettingsDialog)
    yield 600
    picture("settings")
    assert dialog().encoder.get_subtitle() == "Automatic: NVIDIA graphics card, H.265 10-bit", dialog().encoder.get_subtitle()
    assert dialog().encoder.get_selected_item().get_string() == "Automatic: NVIDIA graphics card, H.265 10-bit"
    row = dialog().encoder
    row.activate()
    yield 800
    picture("converters")
    shown = []

    def labels(widget):
        if isinstance(widget, Gtk.Label) and widget.get_mapped():
            shown.append((widget.get_label(), widget.get_layout().is_ellipsized()))
        child = widget.get_first_child()
        while child:
            labels(child)
            child = child.get_next_sibling()
    labels(row)
    assert ("NVIDIA graphics card, H.265 10-bit", False) in shown, shown
    assert not any(cut for _, cut in shown), shown
    row.activate()
    yield 400
    assert dialog().language.get_subtitle() == "Automatic: English", dialog().language.get_subtitle()
    dialog().language.set_selected(list(dialog().values["languages"]).index("fra") + 1)
    yield lambda: "set language fra" in calls()
    assert dialog().language.get_subtitle() == "French"
    small = dialog().get_content_width()
    w.set_default_size(1240, 960)
    yield lambda: dialog().get_content_width() > small
    yield 600
    picture("settings-big")
    w.set_default_size(760, 640)
    yield lambda: dialog().get_content_width() == small
    dialog().quality.set_value(24)
    yield lambda: "set quality 24" in calls()
    dialog().force_close()
    yield 500

    w.watch.set_active(True)
    yield lambda: "resume" in calls()
    assert calls().index("start") < calls().index("resume")

    for name in ("held.json", "failed.tsv", "published.tsv"):
        (state / name).unlink()
    shutil.rmtree(base / "Rips")
    shutil.rmtree(base / "Encoded")
    w.stack.set_visible_child_name("now")
    yield lambda: w.idle.get_visible() and w.empty.get_visible()
    yield 600
    picture("idle")
    assert w.idle.get_visible() and not w.work.get_visible() and w.calm.get_visible() and w.empty.get_visible()

    with open(state / "ripeline.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        lock.write(str(os.getpid()))
        lock.flush()
        put(state / "audio-cd.ignored")
        yield lambda: w.idle.get_title() == "This is a music CD"
        assert not w.music.get_revealed()  # not twice
        yield 600
        picture("music-cd")
        (state / "audio-cd.ignored").unlink()
        yield lambda: w.idle.get_title() == "Put in a disc"

    put(state / "makemkv-key.needed")
    yield lambda: w.key.get_revealed()
    yield 600
    picture("key")
    assert w.idle.get_title() == "Waiting for a MakeMKV key"
    (state / "makemkv-key.needed").unlink()
    yield lambda: not w.key.get_revealed()

    w.set_default_size(380, 640)
    yield 600
    picture("narrow")


def fail(it, why):
    print("FAIL:", why, *calls()[-5:], sep="\n  ")
    it.close()
    app.quit()


def step(it):
    global result
    try:
        wait = next(it)
        if callable(wait):
            limit = time.time() + 20

            def poll():
                if wait():
                    step(it)
                elif time.time() > limit:
                    fail(it, "gave up waiting, line %d" % wait.__code__.co_firstlineno)
                else:
                    return True
                return False
            GLib.timeout_add(100, poll)
        else:
            GLib.timeout_add(wait, lambda: step(it) and False)
        return
    except StopIteration:
        result = 0
        print("GUI test passed")
    except Exception:
        traceback.print_exc()
    app.quit()


app.connect_after("activate", lambda _a: step(story()))
app.run([])
shutil.rmtree(tmp)
sys.exit(result)
