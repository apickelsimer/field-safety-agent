import React, { useState, useEffect, useRef } from "react";
import { FieldSafetyA2AClient, A2UIMessage } from "../lib/a2a_client";
import "./A2UILitSurface";

interface ChatItem {
  id: string;
  role: "user" | "agent";
  text: string;
  a2uiMessages?: A2UIMessage[];
  progressSteps?: any[];
  timestamp: string;
}

interface A2UIGeminiAssistantProps {
  initialPrompt?: string;
  onWorkOrderSelect?: (woId: string) => void;
}

const SAMPLE_PROMPTS = [
  "Generate field safety briefing for WO001 at Dandenong Substation",
  "What are my assigned work orders?",
  "Overview of WO002",
  "What hazards are reported for WO004?",
  "Check emergency warnings near Clayton",
  "What PPE do I need for WO002?",
  "Where is WO001 located?",
];

const tryParseJson = (str?: string) => {
  if (!str) return false;
  try {
    JSON.parse(str);
    return true;
  } catch {
    return false;
  }
};

export const A2UIGeminiAssistant: React.FC<A2UIGeminiAssistantProps> = ({ initialPrompt, onWorkOrderSelect }) => {
  // Start with empty messages so the centered onboarding screen is shown initially
  const [messages, setMessages] = useState<ChatItem[]>([]);
  const [input, setInput] = useState("");
  const [isWorking, setIsWorking] = useState(false);
  const [currentStage, setCurrentStage] = useState<string | null>(null);
  const [progressSteps, setProgressSteps] = useState<any[]>([]);

  const clientRef = useRef<FieldSafetyA2AClient>(new FieldSafetyA2AClient());
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, isWorking, currentStage, progressSteps]);

  useEffect(() => {
    if (initialPrompt && initialPrompt.trim() !== "") {
      handleSend(initialPrompt);
    }
  }, [initialPrompt]);

  const handleSend = async (promptText?: string) => {
    const textToSend = promptText || input;
    if (!textToSend.trim() || isWorking) return;

    const userMsgId = `user-${Date.now()}`;
    const newMessages: ChatItem[] = [
      ...messages,
      {
        id: userMsgId,
        role: "user",
        text: textToSend,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      },
    ];
    setMessages(newMessages);
    if (!promptText) setInput("");
    setIsWorking(true);
    setCurrentStage("Understanding request and querying safety catalogs...");
    setProgressSteps([
      { title: "Understanding request", state: "running", detail: "Analyzing your message and choosing the next action." }
    ]);

    const woMatch = textToSend.match(/WO\d{3}/i);
    if (woMatch && onWorkOrderSelect) {
      onWorkOrderSelect(woMatch[0].toUpperCase());
    }

    const agentMsgId = `agent-${Date.now()}`;
    let accumulatedText = "";
    let accumulatedA2UI: A2UIMessage[] = [];

    try {
      const result = await clientRef.current.send(textToSend, {
        onStage: (stageText, steps) => {
          setCurrentStage(stageText);
          if (steps && Array.isArray(steps)) {
            setProgressSteps(steps);
          } else {
            setProgressSteps((prev) => [
              ...prev.map(s => ({ ...s, state: "done" })),
              { title: stageText, state: "running", detail: "Executing AI tools and reasoning models." }
            ]);
          }
        },
        onA2UIMessage: (newA2ui) => {
          accumulatedA2UI = [...accumulatedA2UI, ...newA2ui];
          setMessages((prev) => {
            const exists = prev.some((m) => m.id === agentMsgId);
            if (exists) {
              return prev.map((m) =>
                m.id === agentMsgId ? { ...m, a2uiMessages: accumulatedA2UI } : m
              );
            }
            return [
              ...prev,
              {
                id: agentMsgId,
                role: "agent",
                text: accumulatedText || "Here is the interactive safety evaluation:",
                a2uiMessages: accumulatedA2UI,
                timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
              },
            ];
          });
        },
      });

      accumulatedText = result.text;
      if (result.a2uiMessages && result.a2uiMessages.length > 0) {
        accumulatedA2UI = result.a2uiMessages;
      }

      setProgressSteps((prev) => {
        const completedSteps = prev.map(s => ({ ...s, state: "done" }));
        setMessages((msgs) => {
          const exists = msgs.some((m) => m.id === agentMsgId);
          if (exists) {
            return msgs.map((m) => {
              if (m.id !== agentMsgId) return m;
              const hasUi = accumulatedA2UI.length > 0 || (m.a2uiMessages && m.a2uiMessages.length > 0);
              const fallbackText = hasUi ? "Here is the interactive field safety evaluation:" : m.text;
              const newText = accumulatedText || (m.text === "Safety analysis complete." && hasUi ? fallbackText : m.text);
              return {
                ...m,
                text: newText,
                a2uiMessages: accumulatedA2UI.length > 0 ? accumulatedA2UI : m.a2uiMessages,
                progressSteps: completedSteps.length > 0 ? completedSteps : m.progressSteps,
              };
            });
          }
          return [
            ...msgs,
            {
              id: agentMsgId,
              role: "agent",
              text: accumulatedText || (accumulatedA2UI.length > 0 ? "Here is the interactive field safety evaluation:" : "Safety analysis complete."),
              a2uiMessages: accumulatedA2UI.length > 0 ? accumulatedA2UI : undefined,
              progressSteps: completedSteps.length > 0 ? completedSteps : undefined,
              timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
            },
          ];
        });
        return [];
      });
    } catch (err: any) {
      console.error("Gemini Assistant A2A RPC Error:", err);
      setMessages((prev) => [
        ...prev,
        {
          id: `error-${Date.now()}`,
          role: "agent",
          text: `Gemini encountered an issue: ${err.message || "Failed to communicate with runtime."}`,
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        },
      ]);
    } finally {
      setIsWorking(false);
      setCurrentStage(null);
    }
  };

  const handleReset = () => {
    clientRef.current.resetConversation();
    setProgressSteps([]);
    setMessages([]);
  };

  return (
    <div className="flex flex-col h-full bg-[var(--m3-surface)] border border-[var(--m3-border)] rounded-2xl shadow-md overflow-hidden">
      {/* Minimalist Header matching reference demo without emojis */}
      <div className="flex items-center justify-between px-6 py-4 bg-[var(--m3-surface)] border-b border-[var(--m3-border)]">
        <div className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-full bg-gradient-to-br from-[#4285f4] to-[#a142f4] flex items-center justify-center text-white shadow-xs">
            {/* Minimal 4-pointed Gemini star SVG */}
            <svg viewBox="0 0 24 24" fill="currentColor" className="w-4 h-4">
              <path d="M12 0L14.59 9.41L24 12L14.59 14.59L12 24L9.41 14.59L0 12L9.41 9.41L12 0Z" />
            </svg>
          </div>
          <div>
            <h3 className="font-bold text-base leading-tight text-[var(--m3-text)]">AI Assistant</h3>
            <span className="text-[11px] text-[var(--m3-text-muted)] flex items-center gap-1.5 mt-0.5 font-medium">
              <span>Agent · A2UI v0.8</span>
              <span className="inline-block w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
            </span>
          </div>
        </div>
        {messages.length > 0 && (
          <button
            onClick={handleReset}
            title="New Session"
            className="px-3 py-1.5 rounded-xl bg-[var(--m3-surface-variant)] hover:bg-[var(--m3-border)] transition-colors text-[var(--m3-text)] border border-[var(--m3-border)] text-xs font-semibold flex items-center gap-1"
          >
            <span>New Session</span>
          </button>
        )}
      </div>

      {/* Main Content Area */}
      <div className="flex-1 overflow-y-auto p-6 bg-[var(--m3-surface)]">
        {messages.length === 0 ? (
          /* Centered Welcome Screen matching agent-a2ui-demo screenshot */
          <div className="flex flex-col items-center justify-center min-h-full py-8 px-4 animate-fadeIn">
            {/* Large 4-pointed Gemini Star Badge */}
            <div className="w-16 h-16 rounded-2xl bg-gradient-to-br from-[#4285f4] via-[#7b1fa2] to-[#a142f4] flex items-center justify-center text-white shadow-lg mb-6 rotate-12 hover:rotate-0 transition-transform duration-300">
              <svg viewBox="0 0 24 24" fill="currentColor" className="w-9 h-9">
                <path d="M12 0L14.59 9.41L24 12L14.59 14.59L12 24L9.41 14.59L0 12L9.41 9.41L12 0Z" />
              </svg>
            </div>

            {/* Centered Gradient Heading */}
            <h2 className="text-2xl md:text-3xl font-bold bg-gradient-to-r from-[#4285f4] via-[#8e24aa] to-[#a142f4] bg-clip-text text-transparent mb-3 text-center tracking-tight">
              Hello, engineer
            </h2>

            {/* Descriptive Subtitle */}
            <p className="text-sm font-medium text-[var(--m3-text-muted)] max-w-md text-center mx-auto mb-8 leading-relaxed">
              Ask me about field safety, get hazard details, check weather conditions, or browse work orders near you.
            </p>
            
            {/* Horizontal Row of Sample Prompt Pills */}
            <div className="flex flex-wrap items-center justify-center gap-3 max-w-2xl mx-auto">
              {SAMPLE_PROMPTS.map((prompt, idx) => (
                <button
                  key={idx}
                  onClick={() => handleSend(prompt)}
                  disabled={isWorking}
                  className="px-4 py-2.5 rounded-full border border-[var(--m3-border)] bg-[var(--m3-surface)] hover:border-[#4285f4] hover:text-[#4285f4] text-xs font-medium text-[var(--m3-text)] transition-all shadow-2xs hover:shadow-sm"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        ) : (
          /* Messages & Inline Reasoning Transcript matching reference demo without emojis */
          <div className="space-y-6 w-full flex flex-col pb-6">
            {messages.map((item) => (
              <div
                key={item.id}
                className={`flex gap-3.5 w-full ${item.role === "user" ? "justify-end" : "justify-start"}`}
              >
                {/* Agent Star SVG Avatar on Left */}
                {item.role === "agent" && (
                  <div className="w-8 h-8 rounded-full bg-gradient-to-br from-[#4285f4] to-[#a142f4] flex-shrink-0 flex items-center justify-center text-white shadow-xs mt-1">
                    <svg viewBox="0 0 24 24" fill="currentColor" className="w-4 h-4">
                      <path d="M12 0L14.59 9.41L24 12L14.59 14.59L12 24L9.41 14.59L0 12L9.41 9.41L12 0Z" />
                    </svg>
                  </div>
                )}

                <div className={`flex flex-col max-w-[85%] ${item.role === "user" ? "items-end" : "items-start"}`}>
                  <div className="flex items-center gap-2 mb-1 px-1">
                    <span className="text-xs font-semibold text-[var(--m3-text-muted)]">
                      {item.role === "user" ? "You" : "Gemini"}
                    </span>
                    <span className="text-[10px] text-[var(--m3-text-muted)]">{item.timestamp}</span>
                  </div>
                  
                  <div
                    className={`rounded-3xl p-5 shadow-xs transition-all ${
                      item.role === "user"
                        ? "bg-[#e8f0fe] dark:bg-[#1a2a4a] text-[#1a73e8] dark:text-[#8ab4f8] rounded-br-xs font-medium border border-[#b0cbff] dark:border-[#1a5cc0]"
                        : "bg-[var(--m3-surface-variant)]/80 text-[var(--m3-text)] rounded-bl-xs border border-[var(--m3-border)]"
                    }`}
                  >
                    {item.role === "user" ? (
                      <p className="text-sm whitespace-pre-wrap leading-relaxed">{item.text}</p>
                    ) : (
                      <div className="space-y-4">
                        {/* Minimized Thought Accordion matching reference demo */}
                        {item.progressSteps && item.progressSteps.length > 0 && (
                          <details className="text-xs group border border-[var(--m3-border)] rounded-xl p-2.5 bg-[var(--m3-surface)] shadow-2xs">
                            <summary className="font-semibold text-[var(--m3-text-muted)] flex items-center justify-between cursor-pointer select-none hover:text-[var(--m3-text)]">
                              <span className="flex items-center gap-1.5">
                                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="w-3.5 h-3.5 text-[#4285f4]">
                                  <path strokeLinecap="round" strokeLinejoin="round" d="M9 21h6M12 3a7 7 0 0 1 7 7c0 2.38-1.19 4.47-3 5.74V17a1 1 0 0 1-1 1H9a1 1 0 0 1-1-1v-1.26C6.19 14.47 5 12.38 5 10a7 7 0 0 1 7-7z" />
                                </svg>
                                <span>Thought for {item.progressSteps.length} step{item.progressSteps.length === 1 ? "" : "s"}</span>
                              </span>
                              <span className="text-[10px] text-[var(--m3-primary)] font-mono">Expand</span>
                            </summary>
                            <div className="mt-2.5 pt-2 border-t border-[var(--m3-border)] space-y-2">
                              {item.progressSteps.map((step: any, idx: number) => (
                                <div key={idx} className="space-y-1">
                                  <div className="flex items-center justify-between text-[11px] font-medium text-[var(--m3-text)]">
                                    <span>• {step.title || step.label || "Reasoning Step"}</span>
                                    <span className="text-[9px] uppercase font-mono text-emerald-600">done</span>
                                  </div>
                                  {step.detail && <p className="text-[10px] text-[var(--m3-text-muted)] pl-3 font-mono leading-relaxed truncate">{step.detail}</p>}
                                </div>
                              ))}
                            </div>
                          </details>
                        )}

                        {/* Clean Human Summary Text */}
                        {item.text && item.text.trim() !== "" && (
                          <p className="text-sm whitespace-pre-wrap leading-relaxed">
                            {item.text.startsWith("{\"beginRendering\":") || item.text.startsWith("{\"validated_a2ui_json\":") || item.text.startsWith("[{\"beginRendering\":") || item.text.startsWith("```") || (item.text === "Safety analysis complete." && item.a2uiMessages && item.a2uiMessages.length > 0)
                              ? "Here is the interactive field safety evaluation:"
                              : item.text}
                          </p>
                        )}
                        {(!item.text || item.text.trim() === "" || item.text.startsWith("{\"beginRendering\":") || item.text.startsWith("{\"validated_a2ui_json\":") || item.text.startsWith("[{\"beginRendering\":") || item.text.startsWith("```") || (item.text === "Safety analysis complete." && item.a2uiMessages && item.a2uiMessages.length > 0)) && item.a2uiMessages && item.a2uiMessages.length > 0 && !item.text && (
                          <p className="text-sm font-medium leading-relaxed">
                            Here is the interactive field safety evaluation:
                          </p>
                        )}

                        {/* Render Native Lit A2UI Surfaces if present */}
                        {item.a2uiMessages && item.a2uiMessages.length > 0 && (
                          <div className="mt-2">
                            <a2ui-lit-client-shell
                              ref={(el: any) => {
                                if (el) {
                                  el.messages = item.a2uiMessages;
                                  if (!el._hasActionHandler) {
                                    el._hasActionHandler = true;
                                    el.addEventListener("a2uiaction", (evt: any) => {
                                      const detail = evt.detail;
                                      const action = detail?.action || detail;
                                      if (!action) return;
                                      const actionName = action.name || action.actionName || detail?.actionName;
                                      if (!actionName) return;
                                      let woId = "WO002";
                                      if (action.context && Array.isArray(action.context)) {
                                        const c = action.context.find((x: any) => x.key === "work_order_id" || x.key === "wo_id");
                                        if (c && c.value) woId = c.value.literalString ?? c.value;
                                      }
                                      if (actionName === "requestSafetyBriefing") {
                                        handleSend(`Give me an AI safety briefing for work order ${woId}`);
                                      } else {
                                        handleSend(`Selected action: ${actionName}`);
                                      }
                                    });
                                  }
                                }
                              }}
                            />
                          </div>
                        )}

                        {/* Minimized Collapsible Drawer for JSONL / Payload */}
                        {((item.a2uiMessages && item.a2uiMessages.length > 0) || (item.text && (item.text.startsWith("{\"beginRendering\":") || item.text.startsWith("{\"validated_a2ui_json\":") || item.text.startsWith("[{\"beginRendering\":") || tryParseJson(item.text)))) && (
                          <details className="mt-3 pt-3 border-t border-[var(--m3-border)] text-xs group">
                            <summary className="font-semibold text-[var(--m3-primary)] flex items-center gap-1.5 cursor-pointer select-none hover:underline">
                              <span>View A2UI JSON Payload (Expand)</span>
                              <span className="text-[10px] bg-[var(--m3-surface-variant)] px-1.5 py-0.5 rounded font-mono">JSONL</span>
                            </summary>
                            <pre className="mt-2 p-3 bg-[var(--m3-surface)] text-[var(--m3-text)] rounded-lg font-mono text-[11px] overflow-x-auto max-h-60 border border-[var(--m3-border)] whitespace-pre-wrap select-text">
                              {JSON.stringify((item.a2uiMessages && item.a2uiMessages.length > 0) ? item.a2uiMessages : (tryParseJson(item.text) ? JSON.parse(item.text) : item.text), null, 2)}
                            </pre>
                          </details>
                        )}
                      </div>
                    )}
                  </div>
                </div>

                {/* Minimalist User Avatar on Right */}
                {item.role === "user" && (
                  <div className="w-8 h-8 rounded-full bg-[#1a73e8] flex-shrink-0 flex items-center justify-center text-white font-bold text-xs shadow-xs mt-1">
                    <span>FE</span>
                  </div>
                )}
              </div>
            ))}

            {/* Inline Thinking / Reasoning Progress Card matching agent-a2ui-demo without emojis */}
            {isWorking && (
              <div className="flex gap-3.5 justify-start animate-fadeIn w-full">
                <div className="w-8 h-8 rounded-full bg-gradient-to-br from-[#4285f4] to-[#a142f4] flex-shrink-0 flex items-center justify-center text-white shadow-xs mt-1 animate-pulse">
                  <svg viewBox="0 0 24 24" fill="currentColor" className="w-4 h-4">
                    <path d="M12 0L14.59 9.41L24 12L14.59 14.59L12 24L9.41 14.59L0 12L9.41 9.41L12 0Z" />
                  </svg>
                </div>

                <div className="max-w-[85%] w-full bg-[var(--m3-surface)] border border-[var(--m3-border)] rounded-2xl p-5 shadow-sm space-y-4">
                  {/* Thinking Header & Progress Sweep */}
                  <div className="space-y-2 pb-3 border-b border-[var(--m3-border)]">
                    <div className="flex items-center justify-between text-xs font-bold text-[var(--m3-text)]">
                      <span className="flex items-center gap-2">
                        {/* Minimalist bulb SVG or text */}
                        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="w-4 h-4 text-[#4285f4]">
                          <path strokeLinecap="round" strokeLinejoin="round" d="M9 21h6M12 3a7 7 0 0 1 7 7c0 2.38-1.19 4.47-3 5.74V17a1 1 0 0 1-1 1H9a1 1 0 0 1-1-1v-1.26C6.19 14.47 5 12.38 5 10a7 7 0 0 1 7-7z" />
                        </svg>
                        <span>Thinking</span>
                      </span>
                      <span className="font-mono text-[var(--m3-primary)]">
                        {isWorking ? "In Progress..." : "Complete"}
                      </span>
                    </div>
                    <div className="w-full h-1.5 bg-[var(--m3-surface-variant)] rounded-full overflow-hidden">
                      <div className={`h-full bg-gradient-to-r from-[#4285f4] to-[#a142f4] rounded-full transition-all duration-500 ${isWorking ? "w-3/4 animate-pulse" : "w-full"}`}></div>
                    </div>
                  </div>

                  {/* Expandable Reasoning & Tool Execution Steps */}
                  {progressSteps && progressSteps.length > 0 ? (
                    <div className="space-y-3 pt-1">
                      {progressSteps.map((step: any, idx: number) => (
                        <div key={idx} className="space-y-1.5 text-xs">
                          <div className="flex items-center justify-between font-semibold text-[var(--m3-text)]">
                            <span className="flex items-center gap-1.5">
                              <span className="text-[var(--m3-primary)] font-bold">{step.state === "done" ? "•" : "›"}</span>
                              <span>{step.title || step.label || "Reasoning Step"}</span>
                            </span>
                            <span className="text-[10px] uppercase text-[var(--m3-text-muted)] font-mono">{step.state}</span>
                          </div>
                          {step.detail && <p className="text-[var(--m3-text-muted)] pl-4 leading-normal">{step.detail}</p>}
                          
                          {step.tools && step.tools.length > 0 && (
                            <div className="pl-4 pt-1 space-y-1 border-l-2 border-[var(--m3-border)] ml-1">
                              {step.tools.map((t: any, tidx: number) => (
                                <div key={tidx} className="flex items-center justify-between text-[11px] text-[var(--m3-text-muted)]">
                                  <span className="font-mono flex items-center gap-1">
                                    <span className="text-emerald-500 font-bold">{t.state === "done" ? "✓" : "•"}</span>
                                    {t.label}
                                  </span>
                                  <span className="text-[9px] uppercase font-semibold">{t.state}</span>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="flex items-center gap-2 text-xs text-[var(--m3-text-muted)] py-1">
                      <span className="w-2 h-2 rounded-full bg-[var(--m3-primary)] animate-ping"></span>
                      <span>{currentStage || "Analyzing field context..."}</span>
                    </div>
                  )}
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      {/* Floating Pill Input Bar matching agent-a2ui-demo without emojis */}
      <div className="p-4 bg-[var(--m3-surface)] border-t border-[var(--m3-border)] flex flex-col items-center">
        <div className="w-full flex items-center gap-2 bg-[var(--m3-surface-variant)] border border-[var(--m3-border)] rounded-full px-5 py-2 shadow-xs focus-within:ring-2 focus-within:ring-[var(--m3-primary)] transition-all">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && handleSend()}
            placeholder="Ask about field safety, work orders, weather..."
            disabled={isWorking}
            className="flex-1 bg-transparent border-none text-sm text-[var(--m3-text)] focus:outline-none placeholder:text-[var(--m3-text-muted)] py-1 disabled:opacity-50"
          />
          <button
            onClick={() => handleSend()}
            disabled={isWorking || !input.trim()}
            title="Send Message"
            className="w-9 h-9 rounded-full bg-gradient-to-r from-[#4285f4] to-[#a142f4] hover:opacity-90 disabled:opacity-40 text-white flex items-center justify-center transition-all shadow-xs flex-shrink-0"
          >
            {/* Minimalist SVG Arrow */}
            <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" className="w-4 h-4">
              <line x1="22" y1="2" x2="11" y2="13" />
              <polygon points="22 2 15 22 11 13 2 9 22 2" />
            </svg>
          </button>
        </div>
        <span className="text-[11px] text-[var(--m3-text-muted)] mt-2 font-medium">
          Gemini can make mistakes. Check important field info.
        </span>
      </div>
    </div>
  );
};
