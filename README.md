# OpenFlag Local

A small, dependency-free, self-hosted feature-flag and remote-configuration CLI. Configuration lives in a JSON file you control, making it suitable for local development, internal tools, edge deployments, and simple services.

## Features

- Create and evaluate boolean feature flags
- Store JSON-valued remote configuration
- Atomic writes to avoid partially-written config files
- Deterministic JSON output for easy scripting
- No network calls, accounts, databases, or third-party dependencies

## Requirements

Python 3.9 or newer.

## Quick start

```bash
python openflag.py --file config/openflag.json init
python openflag.py --file config/openflag.json set-flag checkout_v2 --enabled --description "New checkout experience"
python openflag.py --file config/openflag.json get-flag checkout_v2
python openflag.py --file config/openflag.json set-config api_limits '{"requests_per_minute": 120}'
python openflag.py --file config/openflag.json get-config api_limits
python openflag.py --file config/openflag.json list
```

To disable a flag:

```bash
python openflag.py --file config/openflag.json set-flag checkout_v2 --no-enabled
```

## Store format

```json
{
  "version": 1,
  "flags": {
    "checkout_v2": {
      "enabled": true,
      "description": "New checkout experience",
      "updated_at": "2026-08-24T00:00:00+00:00"
    }
  },
  "config": {
    "api_limits": {"requests_per_minute": 120}
  }
}
```

## Design notes

OpenFlag Local is intentionally a local, file-backed building block rather than a hosted control plane. It does not collect telemetry or send configuration over the network. For production use, place the store on durable storage, manage write access carefully, and distribute the file with your usual deployment mechanism.

## License

MIT. See [LICENSE](LICENSE).
