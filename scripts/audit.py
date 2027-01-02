"""Gate every advisory. A single documented transitive risk is time limited."""

import datetime as dt
import json
import subprocess
import sys

result = subprocess.run(
    [
        sys.executable,
        "-m",
        "pip_audit",
        "--disable-pip",
        "--no-deps",
        "--progress-spinner",
        "off",
        "-f",
        "json",
        "-r",
        "dev.txt",
    ],
    stdout=subprocess.PIPE,
    check=False,
    text=True,
)
if result.returncode not in (0, 1):
    raise SystemExit(result.returncode)
packages = json.loads(result.stdout)["dependencies"]
if not packages:
    raise SystemExit("Missing dependency inventory")
blocked = []
for item in packages:
    if item.get("skip_reason"):
        blocked.append((item["name"], item["skip_reason"]))
    for issue in item.get("vulns", []):
        print(item["name"], issue["id"], issue["fix_versions"])
        # No uploaded image is processed by ImageMath. Recheck the advisory at
        # https://github.com/python-pillow/Pillow/security/advisories/GHSA-rr9w-vmjp-9cg9
        if (
            item["name"].lower() == "pillow"
            and item["version"] == "13.0.0"
            and issue["id"] == "CVE-2026-137940"
            and not issue["fix_versions"]
            and dt.date.today() < dt.date(2027, 2, 1)
        ):
            print("::warning::Pillow ImageMath issue has no fix. Review by 1 Feb 2027.")
        else:
            blocked.append((item["name"], issue["id"]))
if blocked:
    raise SystemExit(f"Unresolved dependency findings: {blocked}")
print("Scanned", len(packages), "packages")
