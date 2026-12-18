# marstek-console

Terminal dashboard for **Marstek**: battery state of charge, solar / home / battery / grid power,
daily totals and a 24-hour state timeline. Pure Python 3.8+, **no dependencies**. UI language: Ukrainian.

Reads live data over the device's local **UDP Open API** (JSON-RPC, no cloud). Runs in demo mode without a device.


> Unofficial project, not affiliated with Marstek. Provided as is. **Not yet verified against real hardware**
> (tested only against the bundled mock device), see [Caveats](#caveats).

Ukrainian: [README.uk.md](README.uk.md)

## Quick start

```bash
python3 marstek_console.py                     # demo data
python3 marstek_console.py --discover          # find devices on the LAN
python3 marstek_console.py --ip=192.168.1.50   # live data
```

Or install: `pip install .` then run `marstek-console --ip=...`.

Enable **Open API** in the Marstek app first and note the UDP port (default 30000).

| Option | Meaning |
|---|---|
| `--ip=ADDR` | device address; without it, demo mode |
| `--discover` | broadcast `Marstek.GetDevice` and list responders |
| `--port=30000` | UDP port set in the app (the console binds the same local port) |
| `--interval=10` | poll period, seconds |
| `--cap=5.12` | capacity in kWh (default: from device `bat_cap`) |
| `--flip-bat` / `--flip-grid` | invert sign of battery / CT power |
| `--no-color` | plain output |
| `--once` | print one frame and exit |
| `--aspect=1.95` | cell height/width; `+` / `-` adjust live |

Terminal size: at least 64×24, truecolor recommended. Day history is stored in `~/.marstek_console.json`.

## Data sources

| Panel | API |
|---|---|
| charge, battery power, capacity | `ES.GetStatus` (`bat_soc`, `bat_power`, `bat_cap`) |
| grid power | `EM.GetStatus` (`total_power`, needs a CT meter) |
| solar | `ES.GetStatus.pv_power` (only models with a PV input) |
| home | computed: grid + solar − battery (needs CT) |

## Caveats

- Sign conventions (battery + = charging, grid + = import) are assumed; use `--flip-bat` / `--flip-grid` if inverted.
- Venus E has no PV input, so *Solar* is 0 and *Home* is underestimated when panels sit on a separate inverter.
- The Open API is unauthenticated: keep the device on a trusted network segment.
- The console owns the local UDP port; do not run it together with another client (e.g. Home Assistant) on the same port.

## Development

```bash
python3 tools/mock_device.py --host=127.0.0.2 --port=30555 &
python3 marstek_console.py --ip=127.0.0.2 --port=30555
```

## License

MIT
