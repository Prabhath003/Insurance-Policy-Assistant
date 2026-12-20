/**
 * Tokenizer. MUST match src/policy_assistant/text/tokenizer.py exactly.
 * The contract is enforced by tests/fixtures/tokenizer_cases.json (read by both test suites).
 */

export const TOKENIZER_VERSION = "v1";

export const STOPWORDS: ReadonlySet<string> = new Set([
  "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for",
  "from", "has", "have", "how", "i", "if", "in", "is", "it", "its", "of", "on",
  "or", "that", "the", "their", "there", "this", "to", "was", "what", "when",
  "where", "which", "who", "will", "with", "would", "you", "your",
]); // prettier-ignore

const TOKEN_RE = /[a-z0-9]+/g;

export function tokenize(text: string): string[] {
  const matches = text.toLowerCase().match(TOKEN_RE) ?? [];
  return matches.filter((t) => t.length > 1 && !STOPWORDS.has(t));
}
