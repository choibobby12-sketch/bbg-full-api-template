# bbg-full-api-template (Bloomberg / xbbg)

Template repo for Bloomberg Terminal workflows (Python + `xbbg`/`blpapi`) with:
- `.cursor/` rules (Bloomberg-focused)
- `docs/` (field reference + notes)
- `examples/` (ready-to-run API examples)

## Prereqs
- Bloomberg Terminal or B-PIPE running (default connection `localhost:8194`)
- Python packages: see `requirements.txt`

## Quickstart
From the repo root:

```powershell
python masterprice.py --ticker "SPX Index" --field PX_LAST
```

Run any script in `examples/`:

```powershell
python examples\\xbbg_example.py
```
