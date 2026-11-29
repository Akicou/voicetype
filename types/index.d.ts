export type VoiceState = 'off' | 'idle' | 'recording' | 'transcribing'
export type VoiceStatus = { state: VoiceState; text: string; hotkey: string }

declare module 'claude-code' {
  interface PluginState {
    'voicetype': { status: VoiceStatus }
  }
}
