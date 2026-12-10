"""Record the digest of the Docker images the runs started from, and check that they did not
change after the runs. No image is downloaded.

The images are read from the FROM lines of jobs/*/*/agent-build-context/Dockerfile.
  - SWE-bench (swebench/... on Docker Hub, tag :latest): digest and date of the last push of the
    tag, from the Docker Hub API.
  - DeepSWE (public.ecr.aws/...): digest from `docker buildx imagetools inspect` (needs Docker
    running) and the date the image was built ("created" in its config).
If the date is before the first run (FIRST_RUN), the image today is the one the runs used.

Run on the Mac (with Docker/Colima started):   python3 scripts/record_image_digests.py [image ...]
  with images: check only those again and update their rows in the existing file.
Output: results/image_digests.csv
"""

import csv
import glob
import json
import subprocess
import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "results" / "image_digests.csv"
FIRST_RUN = "2026-11-15"   # started_at of the first run in jobs/


def images():
    found = set()
    for dockerfile in glob.glob(str(ROOT / "jobs" / "*" / "*" / "agent-build-context" / "Dockerfile")):
        for line in Path(dockerfile).read_text().splitlines():
            if line.startswith("FROM "):
                found.add(line.split()[1])
    return sorted(found)


def docker_hub(image):
    """(digest, date of the last push of the tag) from the Docker Hub API."""
    repository, tag = image.rsplit(":", 1)
    url = f"https://hub.docker.com/v2/repositories/{repository}/tags/{tag}"
    with urllib.request.urlopen(url, timeout=30) as response:
        info = json.load(response)
    return info.get("digest", ""), (info.get("tag_last_pushed") or info.get("last_updated") or "")[:10]


def registry(image):
    """(digest, date the image was built) with docker buildx imagetools inspect.
    Up to 3 tries: the registry sometimes fails a request for network reasons."""
    for attempt in range(3):
        raw = subprocess.run(["docker", "buildx", "imagetools", "inspect", image, "--format", "{{json .}}"],
                             capture_output=True, text=True, timeout=120)
        if raw.returncode == 0:
            break
        time.sleep(5)
    else:
        return "", "error: " + raw.stderr.strip()[:100]
    info = json.loads(raw.stdout)
    digest = (info.get("manifest") or {}).get("digest", "")
    config = info.get("image") or {}
    if "created" not in config:                     # several platforms: take linux/amd64
        config = config.get("linux/amd64") or next(iter(config.values()), {})
    return digest, (config.get("created") or "")[:10]


def main():
    only = sys.argv[1:]
    old_rows = []
    if only and OUTPUT.exists():
        with open(OUTPUT, newline="") as f:
            old_rows = [row for row in csv.DictReader(f) if row["image"] not in only]
    rows = []
    for image in (only or images()):
        try:
            if image.startswith("swebench/"):
                digest, when = docker_hub(image)
                kind = "tag last pushed"
            else:
                digest, when = registry(image)
                kind = "image created"
        except Exception as error:                  # keep going, the row says what failed
            digest, when, kind = "", f"error: {error}"[:100], ""
        unchanged = "yes" if when[:4].isdigit() and when < FIRST_RUN else "CHECK"
        rows.append({"image": image, "digest": digest, "date": when, "date_kind": kind,
                     "unchanged_since_runs": unchanged, "recorded_on": date.today().isoformat()})
        print(f"{unchanged:6} {when:12} {image}", flush=True)
    rows = sorted(old_rows + rows, key=lambda row: row["image"])
    with open(OUTPUT, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} images, {sum(r['unchanged_since_runs'] == 'yes' for r in rows)} unchanged -> {OUTPUT}")


if __name__ == "__main__":
    main()
