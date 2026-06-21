"use client";

import { useEffect, useRef, useState } from "react";
import {
  LiveKitRoom,
  useVoiceAssistant,
  useTranscriptions,
  RoomAudioRenderer,
  useRoomContext,
  useMaybeRoomContext,
} from "@livekit/components-react";
import "@livekit/components-styles";

/* ── Types ─────────────────────────────────────────────── */
interface Message {
  id: string;
  role: "user" | "agent";
  text: string;
  final: boolean;
}

/* ── Inner chat (inside LiveKitRoom) ──────────────────── */
function Chat() {
  const { state, agentTranscriptions, userTranscriptions } = useVoiceAssistant();
  const [messages, setMessages]   = useState<Message[]>([]);
  const [isMuted,  setIsMuted]    = useState(false);
  const bottomRef                 = useRef<HTMLDivElement>(null);
  const room                      = useMaybeRoomContext();

  // Merge LiveKit transcription segments → chat messages
  useEffect(() => {
    const all: Message[] = [];

    for (const seg of userTranscriptions ?? []) {
      all.push({
        id:    "u-" + seg.id,
        role:  "user",
        text:  seg.text,
        final: seg.final ?? false,
      });
    }
    for (const seg of agentTranscriptions ?? []) {
      all.push({
        id:    "a-" + seg.id,
        role:  "agent",
        text:  seg.text,
        final: seg.final ?? false,
      });
    }

    // Sort by first-seen order using id (incremental)
    all.sort((a, b) => a.id.localeCompare(b.id));
    setMessages(all);
  }, [userTranscriptions, agentTranscriptions]);

  // Auto-scroll
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const agentLabel =
    state === "speaking"  ? "Speaking…"  :
    state === "listening" ? "Listening…" :
    state === "thinking"  ? "Thinking…"  : "Ready";

  const agentColor =
    state === "speaking"  ? "#10b981" :
    state === "listening" ? "#3b82f6" :
    state === "thinking"  ? "#f59e0b" : "#6b7280";

  async function toggleMic() {
    if (!room) return;
    const localParticipant = room.localParticipant;
    const enabled = localParticipant.isMicrophoneEnabled;
    await localParticipant.setMicrophoneEnabled(!enabled);
    setIsMuted(enabled);
  }

  return (
    <div style={{ display:"flex", flexDirection:"column", height:"100vh" }}>

      {/* ── Header ───────────────────────────── */}
      <div style={{
        padding: "14px 20px",
        borderBottom: "1px solid #222",
        display: "flex",
        alignItems: "center",
        gap: 10,
        background: "#111",
      }}>
        <span style={{ fontSize:20 }}>🏦</span>
        <div>
          <div style={{ fontWeight:600, fontSize:15 }}>Bank Advisor MR</div>
          <div style={{ fontSize:12, color: agentColor }}>{agentLabel}</div>
        </div>
      </div>

      {/* ── Messages ─────────────────────────── */}
      <div style={{
        flex: 1,
        overflowY: "auto",
        padding: "20px 0",
        display: "flex",
        flexDirection: "column",
        gap: 2,
      }}>
        {messages.length === 0 && (
          <div style={{
            textAlign:"center", color:"#555",
            marginTop: 80, fontSize:14,
          }}>
            <div style={{ fontSize:40, marginBottom:12 }}>🎙</div>
            <div>Press the mic and ask about banking in Mauritania</div>
            <div style={{ marginTop:8, fontSize:12, color:"#444" }}>
              Try: "I am in Nouakchott, I need mobile banking"
            </div>
          </div>
        )}

        {messages.map((msg) => (
          <div
            key={msg.id}
            style={{
              display: "flex",
              justifyContent: msg.role === "user" ? "flex-end" : "flex-start",
              padding: "4px 16px",
            }}
          >
            {msg.role === "agent" && (
              <div style={{
                width:28, height:28, borderRadius:"50%",
                background:"#10b981", fontSize:14,
                display:"flex", alignItems:"center", justifyContent:"center",
                marginRight:8, flexShrink:0, marginTop:4,
              }}>🤖</div>
            )}

            <div style={{
              maxWidth: "70%",
              background: msg.role === "user" ? "#1a6b5a" : "#1e1e1e",
              borderRadius: msg.role === "user"
                ? "18px 18px 4px 18px"
                : "18px 18px 18px 4px",
              padding: "10px 14px",
              fontSize: 14,
              lineHeight: 1.5,
              color: msg.final ? "#ececec" : "#8888aa",
              border: !msg.final ? "1px solid #333" : "none",
            }}>
              {msg.text || "…"}
              {!msg.final && (
                <span style={{ marginLeft:4, animation:"pulse 1s infinite" }}>▌</span>
              )}
            </div>

            {msg.role === "user" && (
              <div style={{
                width:28, height:28, borderRadius:"50%",
                background:"#1a6b5a", fontSize:14,
                display:"flex", alignItems:"center", justifyContent:"center",
                marginLeft:8, flexShrink:0, marginTop:4,
              }}>👤</div>
            )}
          </div>
        ))}

        <div ref={bottomRef} />
      </div>

      {/* ── Input bar ────────────────────────── */}
      <div style={{
        borderTop: "1px solid #222",
        padding: "14px 20px",
        background: "#111",
        display: "flex",
        alignItems: "center",
        gap: 12,
      }}>
        {/* Mic button */}
        <button
          onClick={toggleMic}
          title={isMuted ? "Unmute" : "Mute"}
          style={{
            width: 48, height: 48,
            borderRadius: "50%",
            border: "none",
            cursor: "pointer",
            fontSize: 20,
            display: "flex", alignItems: "center", justifyContent: "center",
            background: isMuted ? "#dc2626" : "#10b981",
            color: "#fff",
            flexShrink: 0,
            transition: "background 0.2s",
          }}
        >
          {isMuted ? "🔇" : "🎙"}
        </button>

        {/* Status hint */}
        <div style={{
          flex:1, padding:"10px 14px",
          background:"#1a1a1a", borderRadius:12,
          border:"1px solid #2a2a2a",
          fontSize:13, color:"#555",
        }}>
          {state === "listening"
            ? "Listening — speak now…"
            : state === "speaking"
            ? "Agent is speaking…"
            : state === "thinking"
            ? "Processing your request…"
            : "Click 🎙 to start speaking"}
        </div>

        {/* Voice waveform dot indicator */}
        <div style={{
          display:"flex", gap:3, alignItems:"center",
        }}>
          {[1,2,3,4,5].map(i => (
            <div key={i} style={{
              width:3, height: state === "speaking" ? `${8 + i * 4}px` : "8px",
              background: state === "speaking" ? "#10b981" : "#333",
              borderRadius:2,
              transition: "height 0.15s",
            }} />
          ))}
        </div>
      </div>

      <RoomAudioRenderer />
    </div>
  );
}


/* ── Root component ────────────────────────────────────── */
export default function ChatInterface() {
  const [token,     setToken]     = useState<string | null>(null);
  const [serverUrl, setServerUrl] = useState("ws://localhost:7880");
  const [manual,    setManual]    = useState("");
  const [loading,   setLoading]   = useState(false);
  const [error,     setError]     = useState("");

  async function connect() {
    setLoading(true);
    setError("");
    try {
      const res = await fetch("http://localhost:8001/token", {
        method:"POST",
        headers:{"Content-Type":"application/json"},
        body: JSON.stringify({ room:"rec", user_id:`user-${Date.now()}` }),
      });
      const data = await res.json();
      if (data.detail) throw new Error(JSON.stringify(data.detail));
      setToken(data.token);
      setServerUrl(data.url || "ws://localhost:7880");
    } catch (e: any) {
      setError("Auto-connect failed. Paste a token below.");
      setLoading(false);
    }
  }

  function connectManual() {
    const t = manual.trim();
    if (!t) return;
    setToken(t);
  }

  /* ── Token generation screen ───────────── */
  if (!token) {
    return (
      <div style={{
        height:"100vh", display:"flex",
        alignItems:"center", justifyContent:"center",
        background:"#0d0d0d",
      }}>
        <div style={{
          width:"100%", maxWidth:440,
          padding:32, textAlign:"center",
        }}>
          <div style={{ fontSize:48, marginBottom:12 }}>🏦</div>
          <h1 style={{ fontSize:22, fontWeight:700, marginBottom:6 }}>Bank Advisor MR</h1>
          <p style={{ color:"#666", fontSize:14, marginBottom:28 }}>
            Voice & chat banking advisor for Mauritania
          </p>

          <button
            onClick={connect}
            disabled={loading}
            style={{
              width:"100%", padding:"14px",
              background: loading ? "#064e3b" : "#10b981",
              color:"#fff", border:"none",
              borderRadius:12, fontSize:15,
              fontWeight:600, cursor:"pointer",
              marginBottom:16,
            }}
          >
            {loading ? "Connecting…" : "🎙  Start Voice Chat"}
          </button>

          {error && (
            <p style={{ color:"#f87171", fontSize:12, marginBottom:12 }}>{error}</p>
          )}

          <div style={{ color:"#444", fontSize:12, marginBottom:10 }}>
            — or paste a token manually —
          </div>

          <textarea
            rows={3}
            value={manual}
            onChange={e => setManual(e.target.value)}
            placeholder="Paste LiveKit JWT token here…"
            style={{
              width:"100%", padding:"10px 12px",
              background:"#1a1a1a", border:"1px solid #2a2a2a",
              borderRadius:10, color:"#ccc",
              fontSize:11, resize:"none", outline:"none",
              fontFamily:"monospace", marginBottom:8,
            }}
          />
          <button
            onClick={connectManual}
            disabled={!manual.trim()}
            style={{
              width:"100%", padding:"10px",
              background: manual.trim() ? "#1f2937" : "#111",
              color: manual.trim() ? "#ccc" : "#444",
              border:"1px solid #2a2a2a",
              borderRadius:10, fontSize:14,
              cursor: manual.trim() ? "pointer" : "default",
            }}
          >
            Connect with token
          </button>
        </div>
      </div>
    );
  }

  /* ── Chat screen ───────────────────────── */
  return (
    <LiveKitRoom
      token={token}
      serverUrl={serverUrl}
      connect={true}
      audio={true}
      video={false}
      style={{ height:"100vh" }}
    >
      <Chat />
    </LiveKitRoom>
  );
}
