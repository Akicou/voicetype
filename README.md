# voicetype

Voice dictation for Claude Code. Press a hotkey, talk, press it again, and the text lands in the prompt. A dot at the right of the prompt footer shows whether the mic is listening, and while you speak the transcript streams into a band above the prompt.

[![License](https://img.shields.io/github/license/Akicou/voicetype)](LICENSE)

Based on [jarrodwatts/claude-stt](https://github.com/jarrodwatts/claude-stt) (MIT, now archived), with these additions:

- **Status indicator** in the prompt footer: blue `● voice` when idle, green `● rec` while recording, yellow while transcribing.
- **Live transcript** above the prompt while you record (local engines).
- **OpenRouter engine** for cloud models such as `x-ai/grok-stt-2.0`.
- **Windows fixes**: the daemon can be stopped and restarted, a stale PID file no longer blocks startup, configs saved with a BOM load, and the default audio device no longer breaks saving the config.

## Install

At the prompt of a Claude Code terminal session:

```
/plugin install voicetype --marketplace Akicou/voicetype
```

Answer `y` to add the marketplace, pick a scope, then run setup:

```
/voicetype:setup
```

From a shell instead:

```
claude plugin install voicetype --marketplace Akicou/voicetype
```

In the desktop app: click + next to the prompt box, then Plugins, Add marketplace with `Akicou/voicetype`, then Add plugin.

Setup creates a virtual environment, installs the Python dependencies, downloads the Moonshine model (~200 MB) and starts the background daemon. Press **ctrl+shift+space** to start recording and again to stop.

If you have the original `claude-stt` plugin installed, uninstall it first: both share one daemon and config.

## Status indicator

| Footer | Meaning |
|--------|---------|
| blue `● voice ctrl+shift+space` | Daemon running, not recording |
| green `● rec` | Recording; the live transcript shows above the prompt |
| yellow `● transcribing` | Recording stopped, final text on its way |
| nothing | Daemon not running (`/voicetype:start`) |

The daemon writes its state to `~/.claude/plugins/claude-stt/state.json` and the plugin's hooks module reads it a few times a second. The live preview re-transcribes the last 20 seconds about once a second, so the band shows the most recent speech; the final text uses the whole recording.

## Engines

| Engine | Where it runs | Live preview | Setup |
|--------|---------------|--------------|-------|
| `moonshine` (default) | Local, CPU | Yes | None |
| `whisper` | Local | Yes | `/voicetype:setup --with-whisper` |
| `openrouter` | OpenRouter API | No (billed per request) | `OPENROUTER_API_KEY` |

### OpenRouter

1. Get a key at [openrouter.ai/keys](https://openrouter.ai/keys) and set it where Claude Code can see it:
   - Windows: `setx OPENROUTER_API_KEY sk-or-...`, then open a new terminal
   - macOS/Linux: `export OPENROUTER_API_KEY=sk-or-...` in your shell profile
2. Set the engine in `~/.claude/plugins/claude-stt/config.toml`:

   ```toml
   [claude-stt]
   engine = "openrouter"
   openrouter_model = "x-ai/grok-stt-2.0"
   ```

3. Restart the daemon: `/voicetype:stop`, then `/voicetype:start`.

Audio is sent to OpenRouter as WAV when you stop recording. The key is read from the environment only and is never written to the config.

## Configuration

Run `/voicetype:config`, or edit `~/.claude/plugins/claude-stt/config.toml` and restart the daemon.

| Option | Values | Default |
|--------|--------|---------|
| `hotkey` | Key combo, e.g. `ctrl+alt+a`, `f9` | `ctrl+shift+space` |
| `mode` | `toggle`, `push-to-talk` | `toggle` |
| `engine` | `moonshine`, `whisper`, `openrouter` | `moonshine` |
| `moonshine_model` | `moonshine/tiny`, `moonshine/base` | `moonshine/base` |
| `whisper_model` | faster-whisper model name | `medium` |
| `openrouter_model` | Any OpenRouter STT model ID | `x-ai/grok-stt-2.0` |
| `audio_device` | Device name or index; omit for the system default | system default |
| `output_mode` | `auto`, `injection`, `clipboard` | `auto` |
| `auto_submit` | `true`, `false`; press Enter after typing so the message sends (needs injection output) | `false` |
| `sound_effects` | `true`, `false` | `true` |
| `max_recording_seconds` | 1-600 | `300` |

On Windows Terminal, `ctrl+shift+space` opens the new-tab menu; use something like `ctrl+alt+a` instead.

## Commands

| Command | Description |
|---------|-------------|
| `/voicetype:setup` | Install dependencies, download the model, start the daemon |
| `/voicetype:start` | Start the daemon |
| `/voicetype:stop` | Stop the daemon |
| `/voicetype:status` | Daemon status and readiness checks |
| `/voicetype:config` | Change settings |

## Requirements

- Python 3.10-3.13
- A microphone
- macOS: Accessibility permission for your terminal (System Settings > Privacy & Security)
- Linux: X11 and `xdotool` (Wayland is limited, WSL is not supported)
- Windows: nothing extra (`pywin32` is installed by setup)

## Troubleshooting

| Problem | Fix |
|---------|-----|
| No dot in the footer | Daemon not running: `/voicetype:status`, then `/voicetype:start`. Logs: `~/.claude/plugins/claude-stt/daemon.log` |
| Hotkey does something else | Another app owns it; change `hotkey` |
| OpenRouter returns nothing | Check `daemon.log` for the HTTP error; confirm `OPENROUTER_API_KEY` is set in the environment Claude Code started from |
| Text goes to the wrong window | Keep Claude Code focused when you start recording |

Set `CLAUDE_STT_LOG_LEVEL=DEBUG` for verbose daemon logs.

## Privacy

With `moonshine` or `whisper`, audio never leaves your machine and is discarded after transcription. With `openrouter`, each recording is sent to OpenRouter and the model's provider. No telemetry.

## Development

```bash
git clone https://github.com/Akicou/voicetype
cd voicetype
python scripts/setup.py --dev --skip-audio-test --skip-model-download --no-start
uv run python -m unittest discover -s tests
claude --plugin-dir .
```

The Python daemon lives in `src/claude_stt/`; the Claude Code indicator is the hooks module `hooks/register.tsx`, with its state contract in `types/index.d.ts`. Check the plugin with `claude plugin validate .`.

## License

MIT. See [LICENSE](LICENSE). Original work © Jarrod Watts.
