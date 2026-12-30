"""Does rip-name pick the right film, and ask when it can't know? Works offline, with data copied from Wikidata (CC0)."""
import importlib.machinery
import importlib.util
from pathlib import Path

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
print("Name test passed")
