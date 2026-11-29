import { atom, read, update } from 'claude-code'
import type { Register } from 'claude-code'

import type { VoiceStatus } from '../types'

const OFF: VoiceStatus = { state: 'off', text: '', hotkey: '' }
const status = atom({ plugin: 'voicetype', key: 'status' } as const, OFF)

// The daemon rewrites state.json every 2s; older than this means it died without cleaning up.
const STALE_MS = 10_000
const POLL_MS = 300
const PREVIEW_CHARS = 600

const COLOR = { idle: '#4ea1ff', recording: 'success', transcribing: 'warning' } as const
const LABEL = { idle: 'voice', recording: 'rec', transcribing: 'transcribing' } as const

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const started = await next(e)
    const home = (await $.env.get('USERPROFILE')) ?? (await $.env.get('HOME'))
    const dir = (await $.env.get('CLAUDE_STT_CONFIG_DIR')) ?? `${home}/.claude/plugins/claude-stt`
    const file = `${dir}/state.json`
    let last = JSON.stringify(OFF)

    $.clock.every(POLL_MS, async () => {
      let current = OFF
      try {
        const s = JSON.parse(String(await $.fs.read(file)))
        if ((await $.clock.now()) - s.ts * 1000 < STALE_MS && s.state in LABEL) {
          current = { state: s.state, text: s.text ?? '', hotkey: s.hotkey ?? '' }
        }
      } catch {
        // No file (daemon stopped) or caught mid-write: show off until the next poll.
      }
      const key = JSON.stringify(current)
      if (key !== last) {
        last = key
        await update($, status, () => current)
      }
    })

    return started
  })

  on('ui.render', { component: 'SessionMode' }, async ($, e, next) => {
    const s = await read($, status)
    if (s.state === 'off') return next(e)

    const { Box, Text } = $.ui.resolve(e)
    const label = s.state === 'idle' && s.hotkey ? `${LABEL.idle} ${s.hotkey}` : LABEL[s.state]
    return (
      <Box flexDirection="row">
        {e.props.modes.length > 0 && <Text dimColor>{e.props.modes.join(' & ')} · </Text>}
        <Text color={COLOR[s.state]}>● </Text>
        <Text dimColor>{label}</Text>
      </Box>
    )
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const s = await read($, status)
    if (e.props.hasSurvey || (s.state !== 'recording' && s.state !== 'transcribing')) {
      return next(e)
    }

    const { Box, Text } = $.ui.resolve(e)
    const text = s.text.length > PREVIEW_CHARS ? `…${s.text.slice(-PREVIEW_CHARS)}` : s.text
    return (
      <Box flexDirection="row">
        <Text color={COLOR[s.state]}>● </Text>
        {text ? <Text>{text}</Text> : <Text dimColor>Listening…</Text>}
      </Box>
    )
  })
}
