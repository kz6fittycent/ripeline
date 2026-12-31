"""Does rip-name pick the right film, and ask when it can't know? Works offline, with data copied from Wikidata (CC0)."""
import importlib.machinery
import importlib.util
import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
BIN = Path(__file__).resolve().parents[2] / "ansible/roles/rip_pipeline/files/bin/rip-name"
loader = importlib.machinery.SourceFileLoader("rip_name", str(BIN))
rip_name = importlib.util.module_from_spec(importlib.util.spec_from_loader("rip_name", loader))
loader.exec_module(rip_name)


def film(name, year, minutes=None, known=20):
    return {"names": [name], "years": [year], "mins": [minutes] if minutes else [], "known": known}


BULLETPROOF = [film("Bulletproof", 1996, 84), film("Bulletproof", 1988, 94), film("Bulletproof Monk", 2003, 104)]
for label, minutes, films, sure in (
        ("BULLETPROOF_US", 103.7, BULLETPROOF, "Bulletproof Monk (2003)"),       # the length decides
        ("BULLETPROOF_US", 84.5, BULLETPROOF, "Bulletproof (1996)"),
        ("BULLETPROOF_US", 120, BULLETPROOF, ""),                                # nothing fits
        ("LEGALLYBLONDE", 96, [film("Legally Blonde", 2001, 92, 50), film("Legally Blonde", 2007, None, 3)], "Legally Blonde (2001)"),
        ("THE_CALL_OF_THE_WILD", 100, [film("The Call of the Wild", 2020, 100, 40), film("The Call of the Wild", 1972, 105, 15)], ""),
        ("OCEANS_THIRTEEN", 122, [film("Ocean's Thirteen", 2007, 122)], "Ocean's Thirteen (2007)"),
        ("2012", 158, [film("2012", 2009, 158, 60)], "2012 (2009)"),
        ("RED", 111, [film("Red Dawn", 1984, 111)], ""),                         # too short a name for half a match
        ("PEARL_HARBOR_DSC1", 95, [film("Pearl Harbor", 2001, 183)], ""),        # half a film
        ("PARODY", 90, [film("Parody XXX", 2010, 90)], "")):
    got = rip_name.pick(rip_name.words(label), minutes, films)
    assert got["sure"] == sure, (label, minutes, got)
assert rip_name.pick(["parody"], 90, [film("Parody XXX", 2010, 90)])["guesses"] == []
assert rip_name.words("WALK_THE_LINE_16X9_WS") == ["walk", "the", "line"]


# A studio's code at the end may go. A number may not: the sequel is another film.
real_search, rip_name.search = rip_name.search, lambda wanted: [film("Peter Pan", 1953, 76, 90)]
assert rip_name.by_name("PETER_PAN_FD", 72.3)["sure"] == "Peter Pan (1953)"
for sequel in ("Peter_Pan_2", "PETER_PAN_II"):
    assert rip_name.by_name(sequel, 72.3) == {"sure": "", "guesses": []}, sequel
rip_name.search = real_search


def disc(title, year, size, length, kind="Movie"):
    return {"title": title, "year": year, "type": kind, "releases": [{"discs": [{"titles": [{"size": size, "duration": length}]}]}]}


HOGS = disc("Wild Hogs", 2007, 4789846016, "1:39:26")
answers = {}
rip_name.discs_with = lambda size: answers["discs"]
rip_name.by_name = lambda name, minutes: answers["name"]


def down(*_args):
    raise OSError("offline")


ask, named = {"sure": "", "guesses": []}, {"sure": "Wild Hogs (2007)", "guesses": []}
for discs, by_name, sure, retry in (
        ([HOGS], ask, "Wild Hogs (2007)", False),
        ([HOGS, HOGS], ask, "Wild Hogs (2007)", False),                                       # two releases of it
        ([HOGS, disc("Other", 2000, 4789846016, "1:39:26")], ask, "", False),                 # two films
        ([disc("Other", 2000, 4789846016, "2:10:00")], ask, "", False),                       # same size by chance
        ([disc("A Show", 2000, 4789846016, "1:39:26", "Series")], named, "", False),          # not a film
        ([], named, "Wild Hogs (2007)", False)):
    answers.update(discs=discs, name=by_name)
    got = rip_name.lookup("WHG0NNW1", 99.6, 4789846016, 5966)
    assert (got["sure"], "retry" in got) == (sure, retry), (discs, got)
answers.update(discs=[HOGS], name=ask)
assert rip_name.lookup("", 0, 40000000, 5966)["sure"] == ""  # an extra: too small to trust
rip_name.discs_with = down
assert "retry" in rip_name.lookup("WHG0NNW1", 99.6, 4789846016, 5966)  # TheDiscDb is down and the name is no help
answers["name"] = named
assert rip_name.lookup("WILD_HOGS", 99.6, 4789846016, 5966) == named    # the name is enough
rip_name.by_name = down
assert "retry" in rip_name.lookup("WHG0NNW1", 99.6)
assert rip_name.file_name("The Santa Clause 3: The Escape Clause", 2006) == "The Santa Clause 3 - The Escape Clause (2006)"



def row(minutes, season="", episode="", kind="Episode", size=None):
    return {"size": size or minutes * 50000000, "duration": "0:%d:00" % minutes, "itemType": kind, "season": season, "episode": episode}


def show(title, *rows, kind="Series"):
    return {"title": title, "year": 2005, "type": kind, "releases": [{"discs": [{"titles": list(rows)}]}]}


def ripped(*minutes):
    return {str(i): [m * 50000000, m * 60] for i, m in enumerate(minutes)}


office = show("The Office", row(21, "4", "3"), row(22, "4", "4"), row(43, "4", "1-2"), row(30, kind="Extra"), row(25, kind=""))
got = rip_name.episodes(ripped(21, 22, 43, 30, 25, 26), [office])
assert got == {"show": "The Office (2005)", "episodes": {"0": [4, 3, 3], "1": [4, 4, 4], "2": [4, 1, 2]}, "extras": ["3"], "repeats": []}, got
got = rip_name.episodes(ripped(21, 22, 43), [show("X", row(21, "1", "1"), row(22, "1", "2"), row(43, "1", "1-2"))])
assert got["repeats"] == ["2"] and len(got["episodes"]) == 2, got                                   # both parts, and joined
got = rip_name.episodes(ripped(21, 43, 64), [show("X", row(21, "4", "19"), row(43, "4", "20-21"), row(64, "4", "19-21"))])
assert got["repeats"] == ["2"] and len(got["episodes"]) == 2, got
assert rip_name.episodes(ripped(5, 43), [show("X", row(5, "1", "1"), row(44, "1", "2"))]) == {}      # one small title: chance
assert rip_name.episodes(ripped(21, 22), [office, show("Other", row(21, "1", "1"), row(22, "1", "2"))]) == {}  # two shows
assert rip_name.episodes(ripped(21, 22), [show("Film", row(21), row(22), kind="Movie")]) == {}
two = show("X", row(21, "1", "1"), row(22, "1", "2")), show("X", row(21, "1", "1"), row(22, "1", "3"))
assert rip_name.episodes(ripped(21, 22), two)["episodes"] == {"0": [1, 1, 1]}                         # two lists disagree
for season, episode, answer in (("Season 2", "7", [2, 7, 7]), ("1", "3 & 4", [1, 3, 4]), ("1", "1-E2", [1, 1, 2]),
                                ("1", "4.5", None), ("", "4", None), ("1", "", None), ("1", "5-2", None)):
    assert rip_name.episode_of(row(20, season, episode)) == answer, (season, episode)

# `ripeline replace` keeps the episode numbers of a disc that TheDiscDb knows. A person's own answer beats them.
with tempfile.TemporaryDirectory() as home:
    os.environ.update(HOME=home, FILM_NAMES="lookup", SHARE=home + "/Library")
    loader = importlib.machinery.SourceFileLoader("rip_publish", str(BIN.with_name("rip-publish")))
    rip_publish = importlib.util.module_from_spec(importlib.util.spec_from_loader("rip_publish", loader))
    loader.exec_module(rip_publish)
    rip_publish.STATE.mkdir(parents=True)
    rip_publish.duration = lambda f: 1500
    rip_publish.jsave(rip_publish.DISCS, {"BOX": {"T1": [1, 1500]}})
    rip_publish.jsave(rip_publish.SHOWS, {"BOX": {"show": "Lost (2004)", "episodes": {"T1": [2, 5, 5]}}})
    for said, name in ((None, "Lost (2004) - S02E05.mp4"), ({"kind": None, "replace": True}, "Lost (2004) - S02E05.mp4"),
                       ({"kind": "tv", "show": "Mine", "season": 1, "first": 3}, "Mine - S01E03.mp4")):
        rip_publish.jsave(rip_publish.OVERRIDES, {"BOX": said} if said else {})
        plan, why = rip_publish.classify("BOX", [Path("/x/BOX/T1.mp4")])
        assert plan and plan[0][1].name == name, (said, plan, why)

print("Name test passed")
