"""The published page and the measured engine must not drift apart."""
import json, os

def test_browser_engine_matches_python():
    path = os.path.join(os.path.dirname(__file__), "..", "data", "parity.json")
    d = json.load(open(path))
    assert d["n"] == 200 and d["matched"] == d["n"], d.get("mismatches")[:2]
    assert d["browser"]["tokens"] == d["python"]["tokens"]
    assert d["browser"]["solved"] == d["python"]["solved"]
