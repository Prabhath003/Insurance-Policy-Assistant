/** Renders answers and citations. All model/policy text goes through textContent. */

import type { AnswerResult } from "../core/answer";
import { el, safeHttpUrl } from "./dom";

const STATUS_LABEL: Record<AnswerResult["status"], string> = {
  answered: "Answer from the language model, grounded in policy sources",
  extractive: "Matching policy passages (no language model answer)",
  no_match: "No relevant policy text found",
  empty_question: "Nothing to answer",
  question_too_long: "Question too long",
};

export function renderAnswerBubble(result: AnswerResult): HTMLElement {
  const children: (Node | string)[] = [];
  children.push(el("p", { class: "answer-text" }, [result.answer]));

  for (const warning of result.warnings) {
    children.push(el("p", { class: "warning", role: "note" }, [warning]));
  }

  if (result.citations.length > 0) {
    const list = el("ol", { class: "citations", "aria-label": "Sources" });
    for (const c of result.citations) {
      const link = safeHttpUrl(c.sourceUrl);
      const sourceNode: Node = link
        ? el("a", { href: link, target: "_blank", rel: "noopener noreferrer" }, [c.policyId])
        : el("span", {}, [c.policyId]);
      list.append(
        el("li", { id: `source-${c.index}` }, [
          `[S${c.index}] `,
          sourceNode,
          ` — ${c.section}`,
        ]),
      );
    }
    children.push(el("div", { class: "citations-wrap" }, [el("h3", {}, ["Sources"]), list]));
  }

  children.push(el("p", { class: "status" }, [STATUS_LABEL[result.status]]));
  children.push(el("p", { class: "disclaimer" }, [result.disclaimer]));
  return el("article", { class: `bubble bubble-${result.status}` }, children);
}
