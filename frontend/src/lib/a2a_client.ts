/**
 * A2A client for communicating with the Field Workforce Safety agent.
 *
 * Uses A2A JSON-RPC to communicate with the agent. Supports capability discovery via /.well-known/agent.json
 * and standard non-blocking `message/send` plus `tasks/get` polling over `/a2a-rpc`.
 */

import config from "./config";

export interface A2UIMessage {
  [key: string]: unknown;
}

export interface SendOptions {
  onStage?: (text: string, progressSteps?: unknown[]) => void;
  onA2UIMessage?: (messages: A2UIMessage[]) => void;
}

interface JsonRpcResult {
  jsonrpc: "2.0";
  id: number;
  result?: unknown;
  error?: { message?: string; code?: number };
}

const POLL_INTERVAL_MS = 750;
const POLL_TIMEOUT_MS = 120_000;
const A2UI_MIME_TYPE = "application/json+a2ui";
const PROGRESS_STAGE_META = "a2uiProgressStage";
const PROGRESS_STEPS_META = "a2uiProgressSteps";

export class FieldSafetyA2AClient {
  #rpcEndpoint: string | null = null;
  #requestId = 0;
  #contextId: string = crypto.randomUUID();

  resetConversation(): void {
    this.#contextId = crypto.randomUUID();
  }

  async #getRpcEndpoint(): Promise<string> {
    if (this.#rpcEndpoint) return this.#rpcEndpoint;

    let backendBase = "";
    if (config.API_ENDPOINT && config.API_ENDPOINT !== "") {
      backendBase = config.API_ENDPOINT.replace(/\/api\/?$/, "");
    } else if (config.WORKORDER_API_ENDPOINT && config.WORKORDER_API_ENDPOINT !== "") {
      backendBase = config.WORKORDER_API_ENDPOINT.replace(/\/api\/workorders\/?$/, "");
    } else {
      const baseUrl = window.location.origin;
      const isLocalDev = (window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") && window.location.port !== "8080";
      backendBase = isLocalDev ? "http://localhost:8080" : baseUrl;
    }

    const cardUrl = `${backendBase}/.well-known/agent.json`;
    try {
      const resp = await fetch(cardUrl);
      if (resp.ok) {
        await resp.json();
        this.#rpcEndpoint = `${backendBase}/a2a-rpc/`;
        return this.#rpcEndpoint;
      }
    } catch {
      // Fallback if discovery endpoint is unreachable locally
    }
    this.#rpcEndpoint = `${backendBase}/a2a-rpc/`;
    return this.#rpcEndpoint;
  }

  async send(
    message: string | Record<string, unknown>,
    options: SendOptions = {},
  ): Promise<{
    text: string;
    a2uiMessages: A2UIMessage[];
  }> {
    return this.#sendPolling(message, options);
  }

  async #sendPolling(
    message: string | Record<string, unknown>,
    options: SendOptions = {},
  ): Promise<{
    text: string;
    a2uiMessages: A2UIMessage[];
  }> {
    const endpoint = await this.#getRpcEndpoint();
    const rpcRequest = this.#buildRpcRequest("message/send", message, {
      blocking: false,
      historyLength: 100,
    });
    const envelope = await this.#postJsonRpc(endpoint, rpcRequest);
    const initial = envelope.result as Record<string, unknown> | undefined;
    if (!initial || typeof initial !== "object") {
      throw new Error("Polling request did not return a task.");
    }

    const taskId = typeof initial["id"] === "string" ? initial["id"] : null;
    if (!taskId) {
      return this.#extractResultFromTask(initial);
    }

    const seenProgress = new Set<string>();
    this.#emitTaskProgress(initial, seenProgress, options);

    const startedAt = Date.now();
    let task = initial;
    while (!this.#isTerminalTask(task)) {
      if (Date.now() - startedAt > POLL_TIMEOUT_MS) {
        throw new Error("Timed out waiting for agent response.");
      }
      await this.#delay(POLL_INTERVAL_MS);
      task = await this.#getTask(endpoint, taskId);
      this.#emitTaskProgress(task, seenProgress, options);
    }

    const finalState = this.#getTaskState(task);
    if (finalState !== "completed") {
      const failureText = this.#extractFailureText(task);
      throw new Error(
        failureText || `The agent stopped with state: ${finalState || "unknown"}.`,
      );
    }

    this.#emitTaskProgress(task, seenProgress, options);
    return this.#extractResultFromTask(task);
  }

  #buildRpcRequest(
    method: "message/send",
    message: string | Record<string, unknown>,
    configuration?: Record<string, unknown>,
  ) {
    let parts: unknown[];
    if (typeof message === "string") {
      parts = [{ text: message }];
    } else {
      parts = [message];
    }
    return {
      jsonrpc: "2.0" as const,
      id: ++this.#requestId,
      method,
      params: {
        message: {
          role: "user",
          parts,
          messageId: crypto.randomUUID(),
          contextId: this.#contextId,
        },
        configuration,
      },
    };
  }

  async #getTask(endpoint: string, taskId: string): Promise<Record<string, unknown>> {
    const rpcRequest = {
      jsonrpc: "2.0" as const,
      id: ++this.#requestId,
      method: "tasks/get",
      params: { id: taskId },
    };
    const envelope = await this.#postJsonRpc(endpoint, rpcRequest);
    const task = envelope.result as Record<string, unknown> | undefined;
    if (!task || typeof task !== "object") {
      throw new Error("tasks/get did not return an object.");
    }
    return task;
  }

  async #postJsonRpc(endpoint: string, rpcRequest: unknown): Promise<JsonRpcResult> {
    const resp = await fetch(endpoint, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(rpcRequest),
    });
    if (!resp.ok) {
      throw new Error(`RPC request failed: ${resp.status}`);
    }
    const result = (await resp.json()) as JsonRpcResult;
    if (result.error) {
      throw new Error(result.error.message || `RPC error ${result.error.code}`);
    }
    return result;
  }

  #isTerminalTask(task: Record<string, unknown>): boolean {
    const state = this.#getTaskState(task);
    return state === "completed" || state === "failed" || state === "cancelled";
  }

  #getTaskState(task: Record<string, unknown>): string | null {
    const status = task["status"] as Record<string, unknown> | undefined;
    if (status && typeof status["state"] === "string") {
      return status["state"];
    }
    if (typeof task["state"] === "string") {
      return task["state"];
    }
    return null;
  }

  #extractFailureText(task: Record<string, unknown>): string | null {
    const status = task["status"] as Record<string, unknown> | undefined;
    if (status && typeof status["error"] === "object" && status["error"]) {
      const err = status["error"] as Record<string, unknown>;
      if (typeof err["message"] === "string") return err["message"];
    }
    return null;
  }

  #formatToolName(name: string): string {
    if (name === "fetch_location_alerts") return "Fetching location alerts...";
    if (name === "get_field_safety_resources") return "Getting field safety resources...";
    if (name === "fetch_weather_forecast") return "Checking weather forecast...";
    if (name === "fetch_emergency_alerts") return "Checking emergency alerts...";
    return `Executing ${name.replace(/_/g, " ")}...`;
  }

  #emitTaskProgress(
    task: Record<string, unknown>,
    seenProgress: Set<string>,
    options: SendOptions,
  ) {
    const history = task["history"] as unknown[] | undefined;
    if (!Array.isArray(history)) return;

    const toolSteps: { title: string; state: "done" | "running"; detail?: string }[] = [];

    for (const item of history) {
      if (!item || typeof item !== "object") continue;
      const msg = item as Record<string, unknown>;
      const parts = msg["parts"] as unknown[] | undefined;
      if (!Array.isArray(parts)) continue;

      const a2uiBatch: A2UIMessage[] = [];
      for (const part of parts) {
        if (!part || typeof part !== "object") continue;
        const p = part as Record<string, unknown>;
        const meta = (p["metadata"] as Record<string, unknown>) || {};
        const isA2UI = p["mimeType"] === A2UI_MIME_TYPE || meta["mimeType"] === A2UI_MIME_TYPE;
        if (isA2UI && p["data"]) {
          const dataStr = typeof p["data"] === "string" ? p["data"] : JSON.stringify(p["data"]);
          if (!seenProgress.has(dataStr)) {
            seenProgress.add(dataStr);
            try {
              const parsed = JSON.parse(dataStr);
              if (Array.isArray(parsed)) {
                a2uiBatch.push(...parsed);
              } else if (typeof parsed === "object") {
                a2uiBatch.push(parsed as A2UIMessage);
              }
            } catch {
              // Ignore parse errors on partial chunks
            }
          }
        } else if (p["metadata"]) {
          const meta = p["metadata"] as Record<string, unknown>;
          if (meta["adk_type"] === "function_call" && p["data"]) {
            const dataObj = p["data"] as Record<string, unknown>;
            const toolName = typeof dataObj["name"] === "string" ? dataObj["name"] : "tool";
            const stepTitle = this.#formatToolName(toolName);
            if (!toolSteps.some(s => s.title === stepTitle)) {
              toolSteps.push({ title: stepTitle, state: "done", detail: JSON.stringify(dataObj["args"] || {}) });
            }
          } else if (meta[PROGRESS_STAGE_META] && options.onStage && typeof p["text"] === "string") {
            options.onStage(p["text"], meta[PROGRESS_STEPS_META] as unknown[] | undefined);
          }
        } else if (typeof p["text"] === "string") {
          const res = this.#extractA2UIMessagesFromText(p["text"]);
          for (const m of res.messages) {
            const mStr = JSON.stringify(m);
            if (!seenProgress.has(mStr)) {
              seenProgress.add(mStr);
              a2uiBatch.push(m);
            }
          }
        }
      }
      if (a2uiBatch.length > 0 && options.onA2UIMessage) {
        options.onA2UIMessage(a2uiBatch);
      }
    }

    if (toolSteps.length > 0 && options.onStage) {
      options.onStage("Executing safety assessment tools...", toolSteps);
    }
  }

  #extractA2UIMessagesFromText(rawText: string): { cleanedText: string; messages: A2UIMessage[] } {
    let text = rawText;
    const messages: A2UIMessage[] = [];
    const actionKeys = ["beginRendering", "surfaceUpdate", "dataModelUpdate", "createSurface", "updateComponents", "updateDataModel", "deleteSurface"];
    const hasActionKey = (obj: any): boolean => obj && typeof obj === "object" && actionKeys.some(k => k in obj);

    // 1. Extract from fenced code blocks (```json, ```a2ui, ```jsonl, or plain ```)
    text = text.replace(/```(?:json|a2ui|jsonl)?\s*([\s\S]*?)\s*```/gi, (match, inner) => {
      const trimmed = inner.trim();
      let foundInFence = false;
      try {
        const parsed = JSON.parse(trimmed);
        const items = Array.isArray(parsed) ? parsed : (parsed.validated_a2ui_json || [parsed]);
        if (Array.isArray(items) && items.some(hasActionKey)) {
          messages.push(...items.filter(hasActionKey));
          foundInFence = true;
        }
      } catch {
        const lines = trimmed.split("\n").map((l: string) => l.trim()).filter((l: string) => l.startsWith("{") && l.endsWith("}"));
        const items: A2UIMessage[] = [];
        for (const line of lines) {
          try {
            const obj = JSON.parse(line);
            if (hasActionKey(obj)) items.push(obj);
          } catch {
            // ignore
          }
        }
        if (items.length > 0) {
          messages.push(...items);
          foundInFence = true;
        }
      }
      return foundInFence ? "" : match;
    });

    // 2. Extract from remaining text if not already stripped
    const trimmedRest = text.trim();
    if (trimmedRest) {
      if (trimmedRest.startsWith("{") || trimmedRest.startsWith("[")) {
        try {
          const parsed = JSON.parse(trimmedRest);
          const items = Array.isArray(parsed) ? parsed : (parsed.validated_a2ui_json || [parsed]);
          if (Array.isArray(items) && items.some(hasActionKey)) {
            messages.push(...items.filter(hasActionKey));
            text = "";
          }
        } catch {
          // ignore
        }
      }
      
      if (text.trim()) {
        const lines = text.split("\n");
        const keepLines: string[] = [];
        for (const line of lines) {
          const l = line.trim();
          if (l.startsWith("{") && l.endsWith("}")) {
            try {
              const obj = JSON.parse(l);
              if (hasActionKey(obj)) {
                messages.push(obj);
                continue;
              }
            } catch {
              // ignore
            }
          }
          keepLines.push(line);
        }
        text = keepLines.join("\n");
      }
    }

    return { cleanedText: text.trim(), messages };
  }

  #extractResultFromTask(task: Record<string, unknown>): {
    text: string;
    a2uiMessages: A2UIMessage[];
  } {
    const artifacts = task["artifacts"] as unknown[] | undefined;
    const history = task["history"] as unknown[] | undefined;
    let text = "";
    const a2uiMessages: A2UIMessage[] = [];

    const processParts = (parts?: unknown[]) => {
      if (!Array.isArray(parts)) return;
      for (const part of parts) {
        if (!part || typeof part !== "object") continue;
        const p = part as Record<string, unknown>;
        const meta = (p["metadata"] as Record<string, unknown>) || {};
        const isA2UI = p["mimeType"] === A2UI_MIME_TYPE || meta["mimeType"] === A2UI_MIME_TYPE;
        if (isA2UI && p["data"]) {
          try {
            const dataStr = typeof p["data"] === "string" ? p["data"] : JSON.stringify(p["data"]);
            const parsed = JSON.parse(dataStr);
            if (Array.isArray(parsed)) {
              a2uiMessages.push(...parsed);
            } else if (typeof parsed === "object") {
              a2uiMessages.push(parsed as A2UIMessage);
            }
          } catch {
            // Ignore
          }
        } else if (typeof p["text"] === "string") {
          const res = this.#extractA2UIMessagesFromText(p["text"]);
          if (res.messages.length > 0) {
            a2uiMessages.push(...res.messages);
          }
          if (res.cleanedText) {
            text += res.cleanedText + "\n";
          }
        }
      }
    };

    if (Array.isArray(artifacts) && artifacts.length > 0) {
      for (const art of artifacts) {
        if (!art || typeof art !== "object") continue;
        processParts((art as Record<string, unknown>)["parts"] as unknown[] | undefined);
      }
    }
    
    if (a2uiMessages.length === 0 && Array.isArray(history)) {
      for (const item of history) {
        if (!item || typeof item !== "object") continue;
        const msg = item as Record<string, unknown>;
        if (msg["role"] === "agent" || msg["role"] === "model") {
          processParts(msg["parts"] as unknown[] | undefined);
        }
      }
    }

    return { text: text.trim(), a2uiMessages };
  }

  #delay(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }
}
