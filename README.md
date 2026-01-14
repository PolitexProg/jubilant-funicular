# tui-player

Terminal-based audio player with a minimal TUI for browsing and playing local audio files.

## Features
- Keyboard-driven playback (play/pause, next, previous, seek, volume)
- Playlist and directory browsing
- Supports common audio backends (ffmpeg/avlib, libmpv, or system player)
- Lightweight, configurable, scriptable

## Requirements
- Python 3.8+
- ffmpeg or a supported audio backend
- Recommended: virtualenv

## Installation
Clone and install:
```bash
git clone https://github.com/youruser/tui-player.git
cd tui-player
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
```

Or install from PyPI (if published):
```bash
pip install tui-player
```

## Usage
Run the player:
```bash
tui-player /path/to/music
# or
python -m tui_player /path/to/music
```
Common flags:
- `-d, --directory` — start directory
- `-c, --config` — custom config file

## Keybindings (default)
- Space — Play/Pause
- N — Next track
- P — Previous track
- ← / → — Seek backward/forward
- ↑ / ↓ — Volume up/down
- Q — Quit

## Configuration
Config file: `~/.config/tui-player/config.yaml` (example keys)
```yaml
audio_backend: ffmpeg
volume: 80
scan_directories:
    - ~/Music
```

## Development
Run tests and linters:
```bash
pip install -r dev-requirements.txt
pytest
flake8
```
Run in editable mode:
```bash
pip install -e .
python -m tui_player --dev
```

## Contributing
1. Fork the repo
2. Create a branch for your feature/fix
3. Open a PR with tests and a short description

## License
MIT — see LICENSE