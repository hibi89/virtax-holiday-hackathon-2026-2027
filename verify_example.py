"""Check the recorded example without installing virtax."""
import json
from pathlib import Path

report = json.loads((Path(__file__).parent / "evidence/Receipt.json").read_text())
created = {row["labels"]["team"]: row for row in report["created"]}
remaining = {row["id"]: row for row in report["retained"]}
atlas, orbit, lima = (created[key] for key in ("Atlas", "Orbit", "Lima"))
assert len(set(row["id"] for row in created.values())) == 3
assert atlas["name"] == orbit["name"]
assert report["removed"] == [atlas["id"]]
assert set(remaining) == {orbit["id"], lima["id"]}
assert remaining[orbit["id"]] == orbit
assert remaining[lima["id"]]["tags"] == ["hold"]
ops = [event["op"] for event in report["events"]]
assert ops == ["CREATE"] * 3 + ["PLAN", "UPDATE", "BLOCK", "PLAN", "CHECK", "REMOVE", "VERIFY"]
assert report["events"][5]["detail"].endswith("0 removed")
print("Recorded example consistent: stale plan blocked, Atlas removed, Orbit and Lima retained.")
