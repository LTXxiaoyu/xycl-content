import concurrent.futures
import hashlib
import json
import os
import re
import shutil
import subprocess
import tarfile
import time
import urllib.request
from datetime import datetime, timezone

ROOT = os.getcwd()
BUILD = os.path.join(ROOT, "build")
REPO = os.environ.get("GITHUB_REPOSITORY", "LTXxiaoyu/xycl-content")
TAG = os.environ.get("RELEASE_TAG", "content-" + datetime.now(timezone.utc).strftime("%Y-%m-%d"))
INDEX_URL = "https://ltxxiaoyu.github.io/xycl-content/index.json"
MODS_INDEX_URL = "https://horizon-rust.github.io/horizon-mods/index.json"
BASE_ID = "minecraft_26_3_base"
MOD_IDS = [
    "jei_horizon", "appleskin_plus", "jade_horizon", "clumps", "zoom",
    "world_atlas", "fps_overlay", "coords_hud", "durabilityviewer",
    "keystrokes", "item_scroller", "right_click_crops", "regions_unexplored",
    "additional_lights", "simplylight", "mcwdoors", "mcwfences", "mcwpaths",
    "mcwtrpdoors", "betterfortresses", "betterendisland", "wayfarer_stones",
    "silentgems",
]
API = "https://api.github.com"


def log(*args):
    print(*args, flush=True)


def http_json(url, timeout=60, retries=3, headers=None):
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=headers or {"User-Agent": "xycl-content-builder"})
            with urllib.request.urlopen(req, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except Exception as error:
            last = error
            time.sleep(1 + attempt)
    raise RuntimeError(f"GET {url} failed: {last}")


def download(url, path, sha1=None, sha256=None, size=None, timeout=120, retries=4):
    if os.path.exists(path) and size is not None and os.path.getsize(path) == size:
        digest = hashlib.sha1() if sha1 else hashlib.sha256()
        with open(path, "rb") as stream:
            for chunk in iter(lambda: stream.read(1 << 20), b""):
                digest.update(chunk)
        if (sha1 and digest.hexdigest() == sha1) or (sha256 and digest.hexdigest() == sha256):
            return path
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "xycl-content-builder"})
            tmp = path + ".part"
            os.makedirs(os.path.dirname(path), exist_ok=True)
            digest = hashlib.sha1() if sha1 else hashlib.sha256()
            total = 0
            with urllib.request.urlopen(req, timeout=timeout) as response, open(tmp, "wb") as out:
                while True:
                    chunk = response.read(1 << 20)
                    if not chunk:
                        break
                    out.write(chunk)
                    digest.update(chunk)
                    total += len(chunk)
            if size is not None and total != size:
                raise RuntimeError(f"size mismatch {total} != {size}")
            if sha1 and digest.hexdigest() != sha1:
                raise RuntimeError("sha1 mismatch")
            if sha256 and digest.hexdigest() != sha256:
                raise RuntimeError("sha256 mismatch")
            os.replace(tmp, path)
            return path
        except Exception as error:
            last = error
            time.sleep(2 + attempt * 2)
    raise RuntimeError(f"download {url} failed: {last}")


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as stream:
        for chunk in iter(lambda: stream.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def release_ensure():
    os.makedirs(BUILD, exist_ok=True)
    check = subprocess.run(["gh", "release", "view", TAG, "--repo", REPO], capture_output=True, text=True)
    if check.returncode != 0:
        subprocess.run(["gh", "release", "create", TAG, "--repo", REPO, "--title", "XYCL content " + TAG,
                        "--notes", "Minecraft 26.3 base package and Horizon content mods."], check=True)


def release_upload(path, asset_name):
    subprocess.run(["gh", "release", "upload", TAG, path + "#" + asset_name, "--repo", REPO, "--clobber"], check=True)


def build_base():
    log("fetching Minecraft 26.3 manifest")
    manifest = http_json("https://piston-meta.mojang.com/mc/game/version_manifest_v2.json")
    entry = next(v for v in manifest["versions"] if v["id"] == "26.3")
    version = http_json(entry["url"])
    base = os.path.join(BUILD, "base")
    shutil.rmtree(base, ignore_errors=True)
    os.makedirs(os.path.join(base, "objects"), exist_ok=True)
    client = version["downloads"]["client"]
    asset_index = version["assetIndex"]
    download(client["url"], os.path.join(base, "client.jar"), sha1=client["sha1"], size=client["size"])
    download(asset_index["url"], os.path.join(base, "index.json"), sha1=asset_index["sha1"], size=asset_index["size"])
    index = json.load(open(os.path.join(base, "index.json"), encoding="utf-8"))
    objects = index["objects"]
    log("downloading", len(objects), "objects")
    tasks = []
    for value in objects.values():
        digest, size = value["hash"], value["size"]
        tasks.append((digest, size))
    unique = sorted(set(tasks))
    done = 0

    def fetch(item):
        digest, size = item
        target = os.path.join(base, "objects", digest[:2], digest)
        download(f"https://resources.download.minecraft.net/{digest[:2]}/{digest}", target, sha1=digest, size=size)
        return 1

    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as pool:
        futures = [pool.submit(fetch, item) for item in unique]
        for future in concurrent.futures.as_completed(futures):
            done += future.result()
            if done % 500 == 0:
                log("objects", done, "/", len(unique))
    tar_path = os.path.join(BUILD, "horizon-base-26.3.tar")
    with tarfile.open(tar_path, "w") as archive:
        archive.add(os.path.join(base, "client.jar"), arcname="client.jar")
        archive.add(os.path.join(base, "index.json"), arcname="index.json")
        objects_dir = os.path.join(base, "objects")
        for prefix in sorted(os.listdir(objects_dir)):
            folder = os.path.join(objects_dir, prefix)
            for name in sorted(os.listdir(folder)):
                archive.add(os.path.join(folder, name), arcname=f"objects/{prefix}/{name}")
    size = os.path.getsize(tar_path)
    digest = sha256_file(tar_path)
    log("base tar", size, digest)
    release_upload(tar_path, "horizon-base-26.3.tar")
    return {
        "id": BASE_ID,
        "name": "Minecraft 26.3",
        "kind": "base",
        "version": "26.3",
        "game": "26.3",
        "author": "Mojang Studios",
        "description": "Minecraft 26.3 基础资源包（客户端 jar、资源索引与全部资源对象）",
        "size": size,
        "sha256": digest,
        "url": f"https://github.com/{REPO}/releases/download/{TAG}/horizon-base-26.3.tar",
        "format": "tar",
    }


def build_mods():
    log("fetching Horizon mod registry")
    registry = http_json(MODS_INDEX_URL, timeout=120)
    projects = {p["id"]: p for p in registry["projects"]}
    out = []
    for mod_id in MOD_IDS:
        project = projects.get(mod_id)
        if not project or project.get("kind") != "mod":
            log("skip", mod_id)
            continue
        version = project["versions"][0]
        info = version["file"]
        asset_name = f"{mod_id}-{version['version']}.hmod"
        target = os.path.join(BUILD, "mods", asset_name)
        log("mod", mod_id, version["version"], info["size"])
        download(info["url"], target, sha256=info["sha256"], size=info["size"], timeout=180)
        release_upload(target, asset_name)
        authors = project.get("authors") or []
        authors = [a.get("name", "") if isinstance(a, dict) else str(a) for a in authors]
        out.append({
            "id": mod_id,
            "name": project["name"],
            "kind": "mod",
            "version": version["version"],
            "game": "26.3",
            "author": ", ".join([a for a in authors if a]),
            "description": project.get("summary") or project.get("description") or "",
            "size": info["size"],
            "sha256": info["sha256"],
            "url": f"https://github.com/{REPO}/releases/download/{TAG}/{asset_name}",
            "license": project.get("license") or "",
            "categories": project.get("categories") or [],
            "source": project.get("source") or "",
        })
    return out


def main():
    want_base = os.environ.get("BUILD_BASE", "true").lower() == "true"
    want_mods = os.environ.get("BUILD_MODS", "true").lower() == "true"
    release_ensure()
    items = []
    try:
        with urllib.request.urlopen(INDEX_URL + "?t=" + str(int(time.time())), timeout=30) as response:
            old = json.loads(response.read().decode("utf-8"))
            items = old.get("items", [])
    except Exception as error:
        log("existing index not fetched:", error)
    by_id = {item["id"]: item for item in items if isinstance(item, dict) and "id" in item}
    if want_base:
        base_item = build_base()
        by_id[base_item["id"]] = base_item
    if want_mods:
        for mod_item in build_mods():
            by_id[mod_item["id"]] = mod_item
    index = {
        "schema": 1,
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "release": TAG,
        "items": list(by_id.values()),
    }
    with open(os.path.join(ROOT, "index.json"), "w", encoding="utf-8") as stream:
        json.dump(index, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
    log("index items:", len(index["items"]))


if __name__ == "__main__":
    main()
