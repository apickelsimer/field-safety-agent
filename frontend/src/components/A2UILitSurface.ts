/**
 * Official A2UI Lit Web Component Client Shell
 * Adopts @a2ui/lit/v0_8 and v0_8.MessageProcessor matching agent-a2ui-demo architecture.
 */

import { ContextProvider } from "@lit/context";
import { LitElement, html, css, nothing } from "lit";
import * as v0_8 from "@a2ui/lit/v0_8";
import { Context } from "@a2ui/lit/ui";
import "@a2ui/lit/ui";

// Mandatory root styling context provider matching agent-a2ui-demo
const EMPTY_CLASSMAP = {};
const A2UI_THEME = {
  components: {
    AudioPlayer: EMPTY_CLASSMAP,
    Button: EMPTY_CLASSMAP,
    Card: EMPTY_CLASSMAP,
    Column: EMPTY_CLASSMAP,
    CheckBox: { container: EMPTY_CLASSMAP, element: EMPTY_CLASSMAP, label: EMPTY_CLASSMAP },
    DateTimeInput: { container: EMPTY_CLASSMAP, element: EMPTY_CLASSMAP, label: EMPTY_CLASSMAP },
    Divider: EMPTY_CLASSMAP,
    Image: {
      all: EMPTY_CLASSMAP, icon: EMPTY_CLASSMAP, avatar: EMPTY_CLASSMAP,
      smallFeature: EMPTY_CLASSMAP, mediumFeature: EMPTY_CLASSMAP,
      largeFeature: EMPTY_CLASSMAP, header: EMPTY_CLASSMAP,
    },
    Icon: EMPTY_CLASSMAP,
    List: EMPTY_CLASSMAP,
    Modal: { backdrop: EMPTY_CLASSMAP, element: EMPTY_CLASSMAP },
    MultipleChoice: { container: EMPTY_CLASSMAP, element: EMPTY_CLASSMAP, label: EMPTY_CLASSMAP },
    Row: EMPTY_CLASSMAP,
    Slider: { container: EMPTY_CLASSMAP, element: EMPTY_CLASSMAP, label: EMPTY_CLASSMAP },
    Tabs: {
      container: EMPTY_CLASSMAP, element: EMPTY_CLASSMAP,
      controls: { all: EMPTY_CLASSMAP, selected: EMPTY_CLASSMAP },
    },
    Text: {
      all: EMPTY_CLASSMAP, h1: EMPTY_CLASSMAP, h2: EMPTY_CLASSMAP, h3: EMPTY_CLASSMAP,
      h4: EMPTY_CLASSMAP, h5: EMPTY_CLASSMAP, caption: EMPTY_CLASSMAP, body: EMPTY_CLASSMAP,
    },
    TextField: { container: EMPTY_CLASSMAP, element: EMPTY_CLASSMAP, label: EMPTY_CLASSMAP },
    Video: EMPTY_CLASSMAP,
    WebFrameUrl: { url: EMPTY_CLASSMAP },
    WebFrame: { url: EMPTY_CLASSMAP, src: EMPTY_CLASSMAP },
  },
  elements: {
    a: EMPTY_CLASSMAP, audio: EMPTY_CLASSMAP, body: EMPTY_CLASSMAP, button: EMPTY_CLASSMAP,
    h1: EMPTY_CLASSMAP, h2: EMPTY_CLASSMAP, h3: EMPTY_CLASSMAP, h4: EMPTY_CLASSMAP,
    h5: EMPTY_CLASSMAP, iframe: EMPTY_CLASSMAP, input: EMPTY_CLASSMAP,
    p: EMPTY_CLASSMAP, pre: EMPTY_CLASSMAP, textarea: EMPTY_CLASSMAP, video: EMPTY_CLASSMAP,
  },
  markdown: {
    p: [], h1: [], h2: [], h3: [], h4: [], h5: [],
    ul: [], ol: [], li: [], a: [], strong: [], em: [],
  },
};

export class A2UILitClientShell extends LitElement {
  static properties = {
    messages: { type: Array }
  };

  private processor = v0_8.Data.createSignalA2uiMessageProcessor();
  private _themeProvider = new ContextProvider(this, {
    context: Context.theme,
    initialValue: A2UI_THEME,
  });

  connectedCallback() {
    super.connectedCallback();
    void this._themeProvider;
  }

  static styles = css`
    :host {
      display: block;
      font-family: var(--font-family, system-ui, -apple-system, sans-serif);
      color: var(--m3-text, #f1f5f9);
    }
    .surface-container {
      margin-top: 0.75rem;
      background: transparent;
      border: none;
      padding: 0;
    }
  `;

  private _messages: any[] = [];
  #surfaceObservers = new WeakMap<Element, MutationObserver>();

  #surfaceStyleSheet = (() => {
    const sheet = new CSSStyleSheet();
    sheet.replaceSync(`
      a2ui-row {
        display: flex !important;
        align-items: center !important;
        flex-wrap: wrap !important;
        gap: 10px !important;
      }
      a2ui-column {
        display: flex !important;
        flex-direction: column !important;
        gap: 6px !important;
      }
      a2ui-card {
        display: flex !important;
        flex-direction: column !important;
        border: 1px solid var(--m3-border, rgba(255, 255, 255, 0.12)) !important;
        background: var(--m3-surface-variant, #1e293b) !important;
        color: var(--m3-text, #f8fafc) !important;
        border-radius: 16px !important;
        padding: 18px !important;
        box-shadow: 0 10px 25px -5px rgba(0, 0, 0, 0.3) !important;
        transition: transform 0.2s, box-shadow 0.2s !important;
        height: 100% !important;
        backdrop-filter: blur(8px) !important;
      }
      a2ui-card:hover {
        transform: translateY(-2px) !important;
        box-shadow: 0 12px 30px -5px rgba(0, 0, 0, 0.4) !important;
        border-color: var(--m3-primary, #60a5fa) !important;
      }
      a2ui-text {
        display: block !important;
        line-height: 1.45 !important;
        margin: 0 !important;
        padding: 1px 0 !important;
        color: inherit !important;
        font-size: 13px !important;
      }
      a2ui-text [class*="h1"], a2ui-text [class*="h2"], a2ui-text [class*="h3"], a2ui-text [class*="h4"] {
        font-weight: 700 !important;
        margin-top: 8px !important;
        margin-bottom: 4px !important;
        color: var(--m3-primary, #60a5fa) !important;
        font-size: 15px !important;
        letter-spacing: -0.01em !important;
      }
      a2ui-text p, a2ui-text div, a2ui-text span {
        margin: 0 !important;
        padding: 0 !important;
      }
      a2ui-tabs {
        display: block !important;
        width: 100% !important;
        margin-bottom: 12px !important;
      }
      a2ui-tabs [role="tablist"], .tab-list, .tabs-controls, a2ui-tabs #buttons {
        display: flex !important;
        gap: 8px !important;
        border-bottom: 1px solid var(--m3-border, rgba(255, 255, 255, 0.12)) !important;
        padding-bottom: 10px !important;
        margin-bottom: 14px !important;
        overflow-x: auto !important;
      }
      a2ui-tabs [role="tab"], button[role="tab"], a2ui-tabs #buttons button {
        background: transparent !important;
        border: 1px solid transparent !important;
        color: var(--m3-text-muted, #94a3b8) !important;
        padding: 6px 16px !important;
        border-radius: 9999px !important;
        font-size: 13px !important;
        font-weight: 600 !important;
        cursor: pointer !important;
        transition: all 0.2s !important;
      }
      a2ui-tabs #buttons button:hover:not([disabled]) {
        background: rgba(255, 255, 255, 0.05) !important;
        color: var(--m3-text, #f8fafc) !important;
      }
      a2ui-tabs [role="tab"][aria-selected="true"], button[role="tab"][aria-selected="true"], .tab-selected, a2ui-tabs #buttons button[disabled] {
        background: var(--m3-primary, #3b82f6) !important;
        color: #ffffff !important;
        box-shadow: 0 2px 10px rgba(59, 130, 246, 0.4) !important;
        cursor: default !important;
        opacity: 1 !important;
      }
      a2ui-button button {
        border: 1px solid var(--m3-primary, #3b82f6) !important;
        color: var(--m3-primary, #3b82f6) !important;
        background: rgba(59, 130, 246, 0.05) !important;
        border-radius: 8px !important;
        padding: 8px 16px !important;
        font-size: 12px !important;
        font-weight: 600 !important;
        cursor: pointer !important;
        transition: all 0.15s !important;
      }
      a2ui-button button:hover {
        background: var(--m3-primary, #3b82f6) !important;
        color: #ffffff !important;
        box-shadow: 0 4px 12px rgba(59, 130, 246, 0.3) !important;
      }
      a2ui-divider, hr {
        border: none !important;
        border-top: 1px solid var(--m3-border, rgba(255, 255, 255, 0.1)) !important;
        margin: 12px 0 !important;
        width: 100% !important;
      }
      a2ui-checkbox {
        display: flex !important;
        align-items: center !important;
        gap: 8px !important;
        font-size: 13px !important;
      }
    `);
    return sheet;
  })();

  private sanitizeA2UIMessages(data: any): any {
    if (typeof data === "string") {
      return data.replace(/(\*\*|\*)/g, "").trim();
    }
    if (Array.isArray(data)) {
      return data.map((item) => this.sanitizeA2UIMessages(item));
    }
    if (data && typeof data === "object") {
      const copy: Record<string, any> = {};
      for (const [key, val] of Object.entries(data)) {
        if (key === "literalString" && typeof val === "string") {
          copy[key] = val.replace(/(\*\*|\*)/g, "").trim();
        } else {
          copy[key] = this.sanitizeA2UIMessages(val);
        }
      }
      return copy;
    }
    return data;
  }

  get messages(): any[] {
    return this._messages;
  }

  set messages(val: any[]) {
    const old = this._messages;
    const cleaned = this.sanitizeA2UIMessages(val);
    this._messages = cleaned;
    if (Array.isArray(cleaned)) {
      try {
        this.processor.processMessages(cleaned as any);
      } catch (e) {
        console.warn("Error processing A2UI messages in Lit client shell:", e);
      }
    }
    this.requestUpdate("messages", old);
  }

  updated() {
    const surfaces = this.renderRoot.querySelectorAll("a2ui-surface");
    for (const el of surfaces) {
      const sr = (el as HTMLElement & { shadowRoot: ShadowRoot | null }).shadowRoot;
      if (!sr) continue;
      this.#adoptIntoAllShadowRoots(sr);
      requestAnimationFrame(() => this.#adoptIntoAllShadowRoots(sr));
      setTimeout(() => this.#adoptIntoAllShadowRoots(sr), 120);
      if (!this.#surfaceObservers.has(el)) {
        const obs = new MutationObserver(() => this.#adoptIntoAllShadowRoots(sr));
        obs.observe(sr, { childList: true, subtree: true });
        this.#surfaceObservers.set(el, obs);
      }
    }
  }

  #adoptIntoAllShadowRoots(root: ShadowRoot | Element) {
    const sheet = this.#surfaceStyleSheet;
    const adopt = (sr: ShadowRoot) => {
      if (!sr.adoptedStyleSheets.includes(sheet)) {
        sr.adoptedStyleSheets = [...sr.adoptedStyleSheets, sheet];
      }
    };
    if (root instanceof ShadowRoot) adopt(root);
    const queue: (Element | ShadowRoot)[] = [root];
    while (queue.length) {
      const node = queue.shift()!;
      const children = node instanceof Element ? [...node.children] : [...node.children];
      for (const c of children) {
        const childShadow = (c as HTMLElement).shadowRoot;
        if (childShadow) {
          adopt(childShadow);
          queue.push(childShadow);
        }
        queue.push(c);
      }
    }
  }

  render() {
    const surfacesMap = this.processor.getSurfaces();
    const entries = [...surfacesMap.entries()];
    if (!entries || entries.length === 0) {
      return nothing;
    }

    return html`
      <div class="a2ui-lit-surfaces">
        ${entries.map(
          ([surfaceId, surface]: [string, any]) => html`
            <div class="surface-container">
              <a2ui-surface
                .surface=${surface}
                .surfaceId=${surfaceId}
                .processor=${this.processor}
                .enableCustomElements=${true}
              ></a2ui-surface>
            </div>
          `
        )}
      </div>
    `;
  }
}

if (!customElements.get("a2ui-lit-client-shell")) {
  customElements.define("a2ui-lit-client-shell", A2UILitClientShell);
}

declare global {
  interface HTMLElementTagNameMap {
    "a2ui-lit-client-shell": A2UILitClientShell;
  }
  namespace JSX {
    interface IntrinsicElements {
      "a2ui-lit-client-shell": any;
    }
  }
  namespace React {
    namespace JSX {
      interface IntrinsicElements {
        "a2ui-lit-client-shell": any;
      }
    }
  }
}
