// Copyright 2026 Google LLC
// Licensed under the Apache License, Version 2.0 (the "License");

import { useState } from "react";
import { Outlet } from "react-router-dom";
import NavBar from "@/components/NavBar";
import { A2UIGeminiAssistant } from "@/components/A2UIGeminiAssistant";

export default function Root() {
  const [geminiPrompt, setGeminiPromptState] = useState<string>("");

  const setGeminiPrompt = (prompt: string) => {
    setGeminiPromptState("");
    setTimeout(() => setGeminiPromptState(prompt), 10);
  };

  return (
    <div className="flex h-[100vh] w-full flex-col bg-[var(--m3-bg)] text-[var(--m3-text)] transition-colors duration-200">
      <NavBar />
      <div className="flex flex-1 overflow-hidden p-4 gap-5 max-w-[1920px] w-full mx-auto">
        {/* Main Operations Pane (Left 60%) */}
        <div className="flex-1 overflow-y-auto pr-1">
          <Outlet context={{ setGeminiPrompt }} />
        </div>
        
        {/* Gemini AI Assistant Side Pane (Right 40%, min width 440px) */}
        <div className="w-[42%] min-w-[440px] max-w-[720px] h-full flex flex-col">
          <A2UIGeminiAssistant 
            initialPrompt={geminiPrompt} 
            onWorkOrderSelect={(woId) => {
              console.info("Gemini Assistant active work order context:", woId);
            }} 
          />
        </div>
      </div>
    </div>
  );
}
