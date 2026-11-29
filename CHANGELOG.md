# Changelog

All notable changes to this project will be documented here.

## [0.2.0] - 2026-11-29
- Renamed to voicetype; forked from jarrodwatts/claude-stt.
- Prompt-footer status dot (idle / recording / transcribing) and live transcript band, via a Claude Code hooks module.
- Daemon writes `state.json` with its state and partial transcript.
- OpenRouter engine (`engine = "openrouter"`, default model `x-ai/grok-stt-2.0`).
- Windows: daemon stop works, dead PIDs are detected, BOM configs load.
- Config with the default audio device saves again.

## [0.1.0] - 2026-01-14
- Initial open source release.
