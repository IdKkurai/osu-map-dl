"""Download osu! maps (.osz) by ID. Standard library only."""
import json
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEADERS = {"User-Agent": "osu-map-dl/1.0"}
MIRRORS = [  # tried in order; {} = beatmapset ID
    "https://catboy.best/d/{}",
    "https://api.nerinyan.moe/d/{}",
    "https://osu.direct/api/d/{}",
]
DELAY = 1.2  # seconds between download starts (max 50 per minute, protects the free mirrors)
STOP = threading.Event()  # set on Ctrl+C so running downloads end early


def parse_id(text):
    """Return ('map'|'set'|'collection', number), or None if the text is not recognised."""
    t = text.strip().lower()
    for kind, pattern in (
        ("collection", r"collections/(\d+)"),
        ("collection", r"^c:?(\d+)$"),
        ("set", r"(?:beatmapsets|/s)/(\d+)"),
        ("map", r"(?:beatmaps|/b)/(\d+)"),
        ("set", r"^s:?(\d+)$"),
        ("map", r"^(\d+)$"),
    ):
        m = re.search(pattern, t)
        if m:
            return kind, int(m.group(1))
    return None


def fetch(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=60)


def find_set_id(map_id):
    """Turn a beatmap (difficulty) ID into its beatmapset ID."""
    for url in (f"https://catboy.best/api/v2/b/{map_id}",
                f"https://osu.direct/api/v2/b/{map_id}"):
        try:
            with fetch(url) as r:
                return int(json.load(r)["beatmapset_id"])
        except (OSError, ValueError, KeyError, TypeError):
            pass
    try:  # fallback: the .osu file from the official site names its set
        with fetch(f"https://osu.ppy.sh/osu/{map_id}") as r:
            m = re.search(r"^BeatmapSetID:\s*(\d+)", r.read().decode("utf-8", "replace"), re.M)
            return int(m.group(1)) if m else None
    except OSError:
        return None


def collection_items(number):
    """Return the mapsets of an osu!Collector collection as 's<ID>' items."""
    try:
        with fetch(f"https://osucollector.com/api/collections/{number}") as r:
            data = json.load(r)
        items = [f"s{int(s['id'])}" for s in data["beatmapsets"]]
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"  Could not read collection {number}: {e}")
        return []
    print(f"  Collection '{data.get('name', number)}': {len(items)} mapsets")
    return items


def file_name(set_id, disposition):
    m = re.search(r"filename\*=utf-8''([^;]+)", disposition, re.I)
    if m:
        name = urllib.parse.unquote(m.group(1))
    else:
        m = re.search(r'filename="?([^";]+)', disposition, re.I)
        name = urllib.parse.unquote(m.group(1)) if m else ""
    name = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name).strip(" .")
    if name.lower().endswith(".osz"):
        name = name[:-4]
    if name.startswith(str(set_id)):
        name = name[len(str(set_id)):].strip(" -_")
    return f"{set_id} {name[:150]}".strip() + ".osz"


def download(set_id, folder):
    part = folder / f"{set_id}.part"
    for mirror in MIRRORS:
        if STOP.is_set():
            return None
        url = mirror.format(set_id)
        host = urllib.parse.urlparse(url).netloc
        try:
            with fetch(url) as r:
                target = folder / file_name(set_id, r.headers.get("Content-Disposition", ""))
                expected = int(r.headers.get("Content-Length") or 0)
                done = 0
                with open(part, "wb") as f:
                    while chunk := r.read(65536):
                        if STOP.is_set():
                            break
                        f.write(chunk)
                        done += len(chunk)
            if STOP.is_set():
                part.unlink(missing_ok=True)
                return None
            if (expected and done != expected) or not zipfile.is_zipfile(part):
                raise ValueError("file was incomplete or not a beatmap")
            part.replace(target)
            print(f"  Saved: {target.name} ({done / 1048576:.1f} MB, {host})")
            return target
        except Exception as e:  # any failure: try the next mirror
            print(f"  s{set_id}: {host} failed: {e}")
            part.unlink(missing_ok=True)
    return None


def load_config():
    """Return (directory, number of parallel downloads)."""
    try:
        config = json.loads((HERE / "config.json").read_text(encoding="utf-8-sig"))
        return config.get("directory", ""), min(max(int(config.get("concurrency", 5)), 1), 10)
    except FileNotFoundError:
        pass
    except (ValueError, TypeError, AttributeError):
        print("config.json is broken (in paths use / or \\\\). Using default settings.")
    return "", 5


def download_folder(chosen):
    folder = Path(chosen) if chosen else HERE / "maps"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def run(items, folder, workers=5):
    STOP.clear()
    pool = ThreadPoolExecutor(max_workers=workers)
    try:
        return process(items, folder, pool)
    finally:
        STOP.set()  # queued and running downloads quit; no effect after a normal finish
        pool.shutdown(wait=True)


def process(items, folder, pool):
    failed, seen, jobs = [], set(), []
    queue = list(items)
    for item in queue:  # collections append their mapsets to the queue
        parsed = parse_id(item)
        if not parsed:
            print(f"Not an ID or osu! link: {item}")
            failed.append(item)
            continue
        kind, number = parsed
        print(f"\n[{item}]")
        if kind == "collection":
            found = collection_items(number)
            queue.extend(found)
            if not found:
                failed.append(item)
            continue
        set_id = number if kind == "set" else find_set_id(number)
        if not set_id:
            print("  Could not find this map. If it is a beatmapset ID, type s in front: s" + str(number))
            failed.append(item)
            continue
        if set_id in seen:
            print("  Same mapset as an earlier ID, skipping.")
            continue
        existing = list(folder.glob(f"{set_id} *.osz")) + list(folder.glob(f"{set_id}.osz"))
        if existing:
            print(f"  Already downloaded: {existing[0].name}")
        else:
            jobs.append((item, pool.submit(download, set_id, folder)))
            time.sleep(DELAY)
        seen.add(set_id)
    try:
        failed += [item for item, job in jobs if not job.result()]
    except BaseException:
        for _, job in jobs:
            job.cancel()
        raise
    return failed


def split_ids(text):
    return [x for x in re.split(r"[\s,]+", text) if x]


def main():
    chosen, workers = load_config()
    folder = download_folder(chosen)
    items = split_ids(" ".join(sys.argv[1:]))
    interactive = not items
    print(f"Saving to: {folder}")
    while True:
        if interactive:
            print("\nPaste map IDs, collection IDs (c44) or links (space or comma separated).")
            print("Mapset ID: put s in front (s39804). Press Enter on an empty line to quit.")
            items = split_ids(input("> "))
            if not items:
                return
        failed = run(items, folder, workers)
        print("\nDone." if not failed else f"\nDone. Failed: {' '.join(failed)}")
        if not interactive:
            sys.exit(1 if failed else 0)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nStopped.")
