"use client";

import {
  LiveKitRoom,
  useVoiceAssistant,
  BarVisualizer,
  VoiceAssistantControlBar,
  RoomAudioRenderer,
  DisconnectButton,
} from "@livekit/components-react";
import "@livekit/components-styles";

interface Props {
  token: string;
  serverUrl: string;
}

function VoiceUI() {
  const { state, audioTrack } = useVoiceAssistant();

  return (
    <div className="flex flex-col items-center justify-between h-full p-6">
      {/* Status */}
      <div className="w-full text-center">
        <h2 className="text-white font-semibold text-xl mb-1">🎙 Voice Advisor</h2>
        <span className={`text-sm font-medium px-3 py-1 rounded-full
          ${state === "speaking" ? "bg-emerald-500/20 text-emerald-300" :
            state === "listening" ? "bg-blue-500/20 text-blue-300" :
            "bg-white/10 text-slate-400"}`}>
          {state === "speaking"  ? "Advisor speaking…"  :
           state === "listening" ? "Listening to you…"  :
           state === "thinking"  ? "Thinking…"          : "Ready"}
        </span>
      </div>

      {/* Waveform visualizer */}
      <div className="w-full flex-1 flex items-center justify-center my-6">
        <BarVisualizer
          state={state}
          trackRef={audioTrack}
          barCount={32}
          className="w-full max-h-40"
          style={{ "--lk-va-bar-width": "3px", "--lk-va-bar-gap": "3px" } as React.CSSProperties}
        />
      </div>

      {/* Controls */}
      <div className="w-full space-y-3">
        <VoiceAssistantControlBar className="w-full justify-center" />
        <DisconnectButton className="w-full py-2 rounded-xl bg-red-500/20 text-red-300
                                     hover:bg-red-500/40 text-sm transition-colors border
                                     border-red-500/30">
          End Session
        </DisconnectButton>
      </div>

      <RoomAudioRenderer />
    </div>
  );
}

export default function VoiceRoom({ token, serverUrl }: Props) {
  return (
    <div className="bg-white/5 rounded-2xl border border-white/10 overflow-hidden">
      <LiveKitRoom
        token={token}
        serverUrl={serverUrl}
        connect={true}
        audio={true}
        video={false}
        className="h-full"
      >
        <VoiceUI />
      </LiveKitRoom>
    </div>
  );
}
