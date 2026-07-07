#!/usr/bin/env python3
"""Deploy application files to an ESP32 running MicroPython via mpremote.

Uses a fast mtime/size check against the last successful sync, then SHA256 only
for files that look new or modified. Opens one mpremote session per run.

Usage:
    python sync_device.py
    python sync_device.py --port COM5
    python sync_device.py --dry-run
    python sync_device.py --force
    python sync_device.py --port COM5 --no-reset

After a full device erase or fresh MicroPython flash, use --force once so every
file is pushed regardless of local sync state. Use --port so the board can be
hard-reset via serial after upload (recommended).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STATE_FILE = ROOT / ".device-sync-state.json"

# Host-only scripts in the repo root (not copied to the device).
HOST_ONLY = frozenset({"sync_device.py"})

DEPLOY_DIRS: tuple[str, ...] = ()

# Optional: seed device config from the example (edit WiFi on the board after).
OPTIONAL_REMOTE = {
    "config.example.json": "data/config.json",
}

SKIP_DIR_NAMES = {"__pycache__", ".git", "node_modules"}
SKIP_SUFFIXES = {".pyc", ".mpy"}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def file_fingerprint(path: Path) -> tuple[int, int]:
    st = path.stat()
    return st.st_mtime_ns, st.st_size


def should_skip(path: Path) -> bool:
    if any(part in SKIP_DIR_NAMES for part in path.parts):
        return True
    return path.suffix.lower() in SKIP_SUFFIXES


def iter_local_files(include_optional: bool):
    for path in sorted(ROOT.glob("*.py")):
        if not path.is_file() or path.name in HOST_ONLY:
            continue
        rel = path.relative_to(ROOT).as_posix()
        yield rel, rel

    for dirname in DEPLOY_DIRS:
        base = ROOT / dirname
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if not path.is_file() or should_skip(path):
                continue
            rel = path.relative_to(ROOT).as_posix()
            yield rel, rel

    if include_optional:
        for local_rel, remote_rel in OPTIONAL_REMOTE.items():
            path = ROOT / local_rel
            if path.is_file():
                yield local_rel, remote_rel


def load_state() -> dict:
    if not STATE_FILE.is_file():
        return {"files": {}}
    try:
        with STATE_FILE.open(encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError):
        return {"files": {}}
    if not isinstance(data.get("files"), dict):
        return {"files": {}}
    return data


def save_state(state: dict) -> None:
    with STATE_FILE.open("w", encoding="utf-8") as fh:
        json.dump(state, fh, indent=2, sort_keys=True)
        fh.write("\n")


def _entry_sha256(entry) -> str | None:
    if entry is None:
        return None
    if isinstance(entry, str):
        return entry
    if isinstance(entry, dict):
        return entry.get("sha256")
    return None


def _entry_fingerprint(entry) -> tuple[int | None, int | None]:
    if not isinstance(entry, dict):
        return None, None
    return entry.get("mtime_ns"), entry.get("size")


def make_state_entry(path: Path, digest: str) -> dict:
    mtime_ns, size = file_fingerprint(path)
    return {"sha256": digest, "mtime_ns": mtime_ns, "size": size}


def _mpremote_module_available() -> bool:
    try:
        import importlib.util

        return importlib.util.find_spec("mpremote") is not None
    except Exception:
        return False


def mpremote_base(port: str | None, *, required: bool = True) -> list[str]:
    exe = shutil.which("mpremote")
    if exe:
        cmd = [exe]
    elif _mpremote_module_available():
        cmd = [sys.executable, "-m", "mpremote"]
    elif not required:
        cmd = [sys.executable, "-m", "mpremote"]
    else:
        raise SystemExit(
            "mpremote not found. Install it with:\n"
            "  python -m pip install mpremote"
        )
    if port:
        cmd.extend(["connect", port])
    return cmd


def resolve_port(port: str | None) -> str | None:
    """Use explicit --port, or the only serial device if exactly one is connected."""
    if port:
        return port
    try:
        from serial.tools import list_ports

        devices = [p.device for p in list_ports.comports()]
    except Exception:
        return None
    if len(devices) == 1:
        print(f"Using serial port {devices[0]}")
        return devices[0]
    return None


def run_mpremote(base: list[str], args: list[str], *, dry_run: bool) -> None:
    cmd = base + args
    if dry_run:
        print(" ", " ".join(cmd))
        return
    subprocess.run(cmd, check=True, cwd=ROOT)


def _reset_step() -> list[str]:
    """mpremote step that calls machine.reset() without waiting for output."""
    return ["exec", "--no-follow", "import machine; machine.reset()"]


def run_mpremote_batch(base: list[str], steps: list[list[str]], *, dry_run: bool) -> None:
    if not steps:
        return
    cmd = list(base)
    for i, step in enumerate(steps):
        if i > 0:
            cmd.append("+")
        cmd.extend(step)
    if dry_run:
        print(" ", " ".join(cmd))
        return
    subprocess.run(cmd, check=True, cwd=ROOT)


def ensure_remote_dirs(
    base: list[str],
    remote_path: str,
    created: set[str],
    *,
    dry_run: bool,
) -> None:
    """Create parent dirs on device; ignore 'already exists' errors."""
    parts = remote_path.split("/")
    for i in range(1, len(parts)):
        remote_dir = ":" + "/".join(parts[:i])
        if remote_dir in created:
            continue
        created.add(remote_dir)
        step = ["fs", "mkdir", remote_dir]
        if dry_run:
            print(" ", " ".join(base + step))
            continue
        subprocess.run(
            base + step,
            cwd=ROOT,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )


def plan_sync(
    include_optional: bool,
    force: bool,
) -> tuple[
    list[tuple[str, str]],
    list[tuple[str, str, str]],
    list[tuple[str, str, str]],
]:
    """Return (to_upload, skipped, state_refresh).

    to_upload: (local_rel, remote_rel) — needs transfer
    skipped: (local_rel, remote_rel, sha256) — unchanged since last sync
    state_refresh: (local_rel, remote_rel, sha256) — content same, mtime/size drift
    """
    state = load_state()
    known = state.get("files", {})
    to_upload: list[tuple[str, str]] = []
    skipped: list[tuple[str, str, str]] = []
    state_refresh: list[tuple[str, str, str]] = []

    for local_rel, remote_rel in iter_local_files(include_optional):
        path = ROOT / local_rel
        mtime_ns, size = file_fingerprint(path)
        prev = known.get(remote_rel)

        if force:
            to_upload.append((local_rel, remote_rel))
            continue

        prev_sha = _entry_sha256(prev)
        prev_mtime, prev_size = _entry_fingerprint(prev)

        if prev is None:
            to_upload.append((local_rel, remote_rel))
            continue

        if (
            prev_mtime is not None
            and prev_size is not None
            and mtime_ns == prev_mtime
            and size == prev_size
        ):
            skipped.append((local_rel, remote_rel, prev_sha or ""))
            continue

        digest = sha256_file(path)
        if prev_sha is not None and digest == prev_sha:
            state_refresh.append((local_rel, remote_rel, digest))
            continue

        to_upload.append((local_rel, remote_rel))

    return to_upload, skipped, state_refresh


def sync(
    *,
    port: str | None,
    dry_run: bool,
    force: bool,
    include_optional: bool,
    reset: bool,
    no_reset: bool,
) -> int:
    port = resolve_port(port)
    to_upload, skipped, state_refresh = plan_sync(include_optional, force)

    do_reset = not no_reset and (bool(to_upload) or reset)

    print(f"Deploy root: {ROOT}")
    print(f"Skipped (unchanged since last sync): {len(skipped)}")
    if state_refresh:
        print(f"Metadata only (no upload): {len(state_refresh)}")
    print(f"To upload: {len(to_upload)}")
    if do_reset:
        print("Hard-reset after sync: yes")

    if not to_upload and not state_refresh and not do_reset:
        print("Nothing to do.")
        return 0

    if to_upload:
        base = mpremote_base(port, required=not dry_run)
    else:
        base = []

    state = load_state()
    known = state.setdefault("files", {})
    created_dirs: set[str] = set()
    steps: list[list[str]] = []

    for local_rel, remote_rel in to_upload:
        local_path = ROOT / local_rel
        remote = ":" + remote_rel
        print(f"{'>' if not dry_run else '?'} {local_rel} -> {remote_rel}")
        ensure_remote_dirs(base, remote_rel, created_dirs, dry_run=dry_run)
        steps.append(["fs", "cp", str(local_path), remote])

    if steps and base:
        if do_reset:
            steps.append(_reset_step())
        run_mpremote_batch(base, steps, dry_run=dry_run)
    elif do_reset:
        # No files uploaded but --reset requested: open a fresh session just for reset.
        base = mpremote_base(port, required=not dry_run)
        if dry_run:
            print(" ", " ".join(base + _reset_step()))
        else:
            subprocess.run(base + _reset_step(), cwd=ROOT)

    if dry_run:
        return 0

    for local_rel, remote_rel in to_upload:
        path = ROOT / local_rel
        known[remote_rel] = make_state_entry(path, sha256_file(path))

    for local_rel, remote_rel, digest in state_refresh:
        path = ROOT / local_rel
        known[remote_rel] = make_state_entry(path, digest)

    if to_upload or state_refresh:
        save_state(state)

    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Incremental deploy to ESP32 via mpremote.",
    )
    parser.add_argument(
        "-p",
        "--port",
        help="Serial port or device name (e.g. COM5). Omit to use mpremote default.",
    )
    parser.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="Show what would be uploaded without touching the device.",
    )
    parser.add_argument(
        "-f",
        "--force",
        action="store_true",
        help="Upload all deploy files and ignore local sync state.",
    )
    parser.add_argument(
        "--reset-state",
        action="store_true",
        help="Delete local sync state and exit (use before --force after a reflash).",
    )
    parser.add_argument(
        "--with-config",
        action="store_true",
        help="Also sync config.example.json to /data/config.json when changed.",
    )
    parser.add_argument(
        "--no-reset",
        action="store_true",
        help="Do not hard-reset the board after uploading files.",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Hard-reset even when no files were uploaded.",
    )
    args = parser.parse_args(argv)

    if args.reset and args.no_reset:
        parser.error("use only one of --reset or --no-reset")

    if args.reset_state:
        if STATE_FILE.is_file():
            STATE_FILE.unlink()
            print(f"Removed {STATE_FILE}")
        else:
            print("No sync state file.")
        return 0

    try:
        return sync(
            port=args.port,
            dry_run=args.dry_run,
            force=args.force,
            include_optional=args.with_config,
            reset=args.reset,
            no_reset=args.no_reset,
        )
    except subprocess.CalledProcessError as exc:
        print(f"mpremote failed (exit {exc.returncode})", file=sys.stderr)
        return exc.returncode or 1
    except KeyboardInterrupt:
        print("\nCancelled.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
