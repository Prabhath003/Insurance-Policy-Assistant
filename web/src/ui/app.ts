/** Page controller: wires the chat form, payer selector, key settings and index loading. */

import { answerQuestion, type AnswerResult, type TextGenerator } from "../core/answer";
import { loadManifest, loadPayerIndex } from "../core/index-loader";
import type { Manifest, PayerIndex } from "../core/types";
import {
  config,
  MODEL_OPTIONS,
  resolveKey,
  resolveModel,
  USER_KEY_STORAGE,
  USER_MODEL_STORAGE,
  type KeySource,
} from "../config";
import { GeminiClient } from "../llm/gemini";
import { byId, el } from "./dom";
import { renderAnswerBubble } from "./render";

const EXAMPLES = [
  "How many physical therapy visits are covered per year?",
  "What must be documented before a lumbar MRI is approved?",
  "What are the renewal criteria for a biologic for psoriasis?",
];

interface AppState {
  manifest: Manifest | null;
  index: PayerIndex | null;
  llm: TextGenerator | null;
  keySource: KeySource;
  busy: boolean;
}

const state: AppState = { manifest: null, index: null, llm: null, keySource: "none", busy: false };


type KeyBannerState = "demo" | "visitor" | "none" | "rejected";

function setKeyBanner(state: KeyBannerState, detail: string): void {
  const titles: Record<KeyBannerState, string> = {
    demo: "Gemini key: demo key active",
    visitor: "Gemini key: your key active",
    none: "Gemini key: not set (passage mode)",
    rejected: "Gemini key rejected",
  };
  const banner = byId("key-banner");
  banner.dataset.state = state;
  byId("key-title").textContent = titles[state];
  byId("key-status").textContent = detail;
}

function configureLlm(): void {
  const { key, source } = resolveKey(sessionStorage, config.demoKey);
  const model = resolveModel(sessionStorage, config.model);
  state.keySource = source;
  state.llm = key ? new GeminiClient({ apiKey: key, model }) : null;
  const select = byId<HTMLSelectElement>("model-select");
  select.replaceChildren(...MODEL_OPTIONS.map((m) => el("option", { value: m.id }, [m.label])));
  if (!MODEL_OPTIONS.some((m) => m.id === model)) {
    select.append(el("option", { value: model }, [`${model} (custom)`]));
  }
  select.value = model;

  if (source === "none") {
    setKeyBanner("none", "Answers show matching policy passages. Add a key to get generated answers.");
  } else {
    const who = source === "visitor" ? "Your key" : "The demo key";
    setKeyBanner(
      source,
      `${who} is configured. Model: ${model}. It is checked when you ask the first question.`,
    );
  }
}

/** If Gemini refuses the key, say so in the banner instead of silently falling back. */
function reportKeyProblem(result: AnswerResult): void {
  const warning = result.warnings.find((w) => /HTTP 40[13]/.test(w));
  if (warning) {
    setKeyBanner(
      "rejected",
      "Gemini refused the request (" + (warning.match(/HTTP \d+/)?.[0] ?? "auth error") +
        "). Check the key and model in Change key or model. Passages are shown meanwhile.",
    );
  }
}

function appendMessage(node: HTMLElement): void {
  const log = byId("messages");
  log.append(node);
  node.scrollIntoView({ behavior: "smooth", block: "end" });
}

function setBusy(busy: boolean): void {
  state.busy = busy;
  byId<HTMLButtonElement>("send").disabled = busy;
  byId<HTMLInputElement>("question").disabled = busy;
}

async function ask(question: string): Promise<void> {
  if (!state.index || state.busy) return;
  appendMessage(el("article", { class: "bubble bubble-user" }, [el("p", {}, [question])]));
  setBusy(true);
  const pending = el("article", { class: "bubble bubble-pending", "aria-live": "polite" }, [
    el("p", {}, ["Searching policies…"]),
  ]);
  appendMessage(pending);
  let result: AnswerResult;
  try {
    result = await answerQuestion(state.index, question, state.llm);
  } catch (err) {
    result = {
      status: "extractive",
      answer: "Something went wrong while searching. Please try again.",
      citations: [],
      warnings: [err instanceof Error ? err.message : String(err)],
      disclaimer: state.index.disclaimer,
    };
  } finally {
    setBusy(false);
  }
  reportKeyProblem(result);
  pending.replaceWith(renderAnswerBubble(result));
  byId<HTMLInputElement>("question").focus();
}

async function switchPayer(payerId: string): Promise<void> {
  const entry = state.manifest?.payers.find((p) => p.id === payerId);
  if (!entry) return;
  byId("payer-disclaimer").textContent = entry.disclaimer;
  state.index = await loadPayerIndex(config.baseUrl, entry.index);
  byId("messages").replaceChildren();
  appendMessage(
    el("article", { class: "bubble bubble-system" }, [
      el("p", {}, [`Loaded ${state.index.payerName} (${state.index.chunks.length} passages).`]),
    ]),
  );
}

function renderExamples(): void {
  const box = byId("examples");
  box.replaceChildren(
    ...EXAMPLES.map((text) =>
      el("button", { type: "button", class: "chip" }, [text]),
    ),
  );
  box.addEventListener("click", (event) => {
    const target = event.target as HTMLElement;
    if (target.matches("button.chip")) {
      byId<HTMLInputElement>("question").value = target.textContent ?? "";
      byId<HTMLFormElement>("ask-form").requestSubmit();
    }
  });
}

function wireSettings(): void {
  const dialog = byId<HTMLDialogElement>("settings");
  byId("open-settings").addEventListener("click", () => dialog.showModal());
  byId("banner-settings").addEventListener("click", () => dialog.showModal());
  byId("close-settings").addEventListener("click", () => dialog.close());
  byId("save-key").addEventListener("click", () => {
    const value = byId<HTMLInputElement>("user-key").value.trim();
    if (value) sessionStorage.setItem(USER_KEY_STORAGE, value);
    sessionStorage.setItem(USER_MODEL_STORAGE, byId<HTMLSelectElement>("model-select").value);
    byId<HTMLInputElement>("user-key").value = "";
    configureLlm();
    dialog.close();
  });
  byId("clear-key").addEventListener("click", () => {
    sessionStorage.removeItem(USER_KEY_STORAGE);
    sessionStorage.removeItem(USER_MODEL_STORAGE);
    configureLlm();
  });
}

export async function startApp(): Promise<void> {
  renderExamples();
  wireSettings();
  configureLlm();
  byId("ask-form").addEventListener("submit", (event) => {
    event.preventDefault();
    const input = byId<HTMLInputElement>("question");
    const question = input.value;
    input.value = "";
    void ask(question);
  });

  try {
    state.manifest = await loadManifest(config.baseUrl);
    const select = byId<HTMLSelectElement>("payer");
    select.replaceChildren(
      ...state.manifest.payers.map((p) => el("option", { value: p.id }, [p.name])),
    );
    select.addEventListener("change", () => void switchPayer(select.value));
    await switchPayer(select.value);
    byId<HTMLFormElement>("ask-form").hidden = false;
  } catch (err) {
    byId("load-error").textContent = `Could not load policy data: ${
      err instanceof Error ? err.message : String(err)
    }`;
    byId("load-error").hidden = false;
  }
}
