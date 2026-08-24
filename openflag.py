#!/usr/bin/env python3
"""OpenFlag Local: dependency-free, file-backed feature flags and remote config."""
from __future__ import annotations

import argparse
import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_STORE = {"version": 1, "flags": {}, "config": {}}


def fail(message: str) -> None:
    raise SystemExit(f"error: {message}")


def load_store(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"version": 1, "flags": {}, "config": {}}
    try:
        store = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        fail(f"cannot read {path}: {exc}")
    if not isinstance(store, dict) or not isinstance(store.get("flags", {}), dict) or not isinstance(store.get("config", {}), dict):
        fail("store must be a JSON object with 'flags' and 'config' objects")
    store.setdefault("version", 1)
    store.setdefault("flags", {})
    store.setdefault("config", {})
    return store


def save_store(path: Path, store: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(store, indent=2, sort_keys=True) + "\n"
    handle = tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False)
    try:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
        handle.close()
        os.replace(handle.name, path)
    except OSError as exc:
        try:
            handle.close()
            Path(handle.name).unlink(missing_ok=True)
        finally:
            fail(f"cannot write {path}: {exc}")


def parse_json(value: str, label: str) -> Any:
    try:
        return json.loads(value)
    except json.JSONDecodeError as exc:
        fail(f"{label} must be valid JSON: {exc.msg}")


def print_json(value: Any) -> None:
    print(json.dumps(value, indent=2, sort_keys=True))


def command_init(args: argparse.Namespace) -> None:
    path = Path(args.file)
    if path.exists() and not args.force:
        fail(f"{path} already exists; use --force to replace it")
    save_store(path, DEFAULT_STORE)
    print(f"Initialized {path}")


def command_set_flag(args: argparse.Namespace) -> None:
    path = Path(args.file)
    store = load_store(path)
    store["flags"][args.name] = {
        "enabled": args.enabled,
        "description": args.description or "",
        "updated_at": datetime.now(timezone.utc).isoformat(),
    }
    save_store(path, store)
    print(f"Flag '{args.name}' set to {args.enabled}")


def command_get_flag(args: argparse.Namespace) -> None:
    flag = load_store(Path(args.file))["flags"].get(args.name)
    if flag is None:
        print_json({"name": args.name, "enabled": False, "source": "default"})
        return
    print_json({"name": args.name, **flag, "source": "store"})


def command_set_config(args: argparse.Namespace) -> None:
    value = parse_json(args.value, "config value")
    path = Path(args.file)
    store = load_store(path)
    store["config"][args.key] = value
    save_store(path, store)
    print(f"Config '{args.key}' updated")


def command_get_config(args: argparse.Namespace) -> None:
    config = load_store(Path(args.file))["config"]
    if args.key not in config:
        fail(f"config key '{args.key}' does not exist")
    print_json({"key": args.key, "value": config[args.key]})


def command_list(args: argparse.Namespace) -> None:
    store = load_store(Path(args.file))
    print_json({"flags": store["flags"], "config": store["config"]})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Self-hosted feature flags and remote config stored in JSON")
    parser.add_argument("--file", default="openflag.json", help="JSON store path (default: openflag.json)")
    commands = parser.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="create a store")
    init.add_argument("--force", action="store_true", help="replace an existing store")
    init.set_defaults(func=command_init)
    set_flag = commands.add_parser("set-flag", help="create or update a flag")
    set_flag.add_argument("name")
    set_flag.add_argument("--enabled", action=argparse.BooleanOptionalAction, default=True)
    set_flag.add_argument("--description")
    set_flag.set_defaults(func=command_set_flag)
    get_flag = commands.add_parser("get-flag", help="evaluate a flag")
    get_flag.add_argument("name")
    get_flag.set_defaults(func=command_get_flag)
    set_config = commands.add_parser("set-config", help="set a JSON config value")
    set_config.add_argument("key")
    set_config.add_argument("value", help="valid JSON, e.g. '{\"timeout\": 30}'")
    set_config.set_defaults(func=command_set_config)
    get_config = commands.add_parser("get-config", help="read a config value")
    get_config.add_argument("key")
    get_config.set_defaults(func=command_get_config)
    listing = commands.add_parser("list", help="print all flags and config")
    listing.set_defaults(func=command_list)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
