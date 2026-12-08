"""Optional LLM enrichment for resume-pdf.

Uses an OpenAI-compatible chat-completions endpoint through the standard
library. The model returns validated JSON, never HTML. Every generated section
must quote an exact source excerpt; invalid responses fall back to the source.
"""
import json
import os
import re
import time
import urllib.error
import urllib.request

FIELDS = (
    ("eli5", "ELI5"),
    ("analogy", "Analogy"),
    ("under_hood", "Under the hood"),
    ("where_breaks", "Where it breaks"),
    ("teach_back", "Teach back"),
)

SYSTEM_PROMPT = """You turn course material into grounded study notes.
Return one JSON object with exactly these keys: heading, eli5, analogy,
under_hood, where_breaks, teach_back, source_excerpt.
- heading must exactly equal the supplied heading.
- eli5: one plain beginner-friendly sentence grounded in the source.
- analogy: one short everyday comparison that does not add technical claims.
- under_hood: accurate mechanics using only facts in the source.
- where_breaks: a limitation or failure stated or directly implied by the source.
- teach_back: one sentence the learner can say to verify understanding.
- source_excerpt: one exact contiguous sentence copied from the source.
Do not invent facts, questions, answers, citations, or HTML. Return JSON only."""


class LLMError(Exception):
    pass


def config_from_env(model=None, base_url=None, max_sections=12):
    """Read provider configuration without accepting secrets on the CLI."""
    return {
        "api_key": os.environ.get("RESUME_PDF_LLM_API_KEY") or os.environ.get("OPENAI_API_KEY", ""),
        "base_url": (base_url or os.environ.get("RESUME_PDF_LLM_BASE_URL")
                     or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/"),
        "model": model or os.environ.get("RESUME_PDF_LLM_MODEL")
                 or os.environ.get("OPENAI_MODEL") or "gpt-4o-mini",
        "max_sections": max(0, int(max_sections)),
    }


def _extract_json(text):
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start >= 0 and end > start:
            return json.loads(text[start:end + 1])
        raise


def _normalise_space(text):
    return re.sub(r"\s+", " ", text).strip()


def validate_section(data, heading, source):
    """Validate model output and return canonical fields, or raise LLMError."""
    if not isinstance(data, dict):
        raise LLMError("response is not a JSON object")
    if data.get("heading") != heading:
        raise LLMError("heading does not match the source section")
    fields = {}
    for key, _ in FIELDS:
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            raise LLMError(f"missing or empty field: {key}")
        if len(value) > 1600:
            raise LLMError(f"field too long: {key}")
        fields[key] = value.strip()
    excerpt = data.get("source_excerpt")
    if not isinstance(excerpt, str) or len(excerpt.strip()) < 12:
        raise LLMError("missing source_excerpt")
    if _normalise_space(excerpt) not in _normalise_space(source):
        raise LLMError("source_excerpt is not an exact source quote")
    return fields


class OpenAICompatibleProvider:
    """Small provider interface; tests can substitute any object with complete()."""

    def __init__(self, config, timeout=45, retries=2):
        self.config = config
        self.timeout = timeout
        self.retries = retries

    def complete(self, heading, source):
        payload = {
            "model": self.config["model"],
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": f"Heading: {heading}\n\nSource:\n{source}"},
            ],
        }
        body = json.dumps(payload).encode("utf-8")
        request = urllib.request.Request(
            self.config["base_url"] + "/chat/completions",
            data=body,
            headers={
                "Authorization": "Bearer " + self.config["api_key"],
                "Content-Type": "application/json",
            },
            method="POST",
        )
        last_error = None
        for attempt in range(self.retries + 1):
            try:
                with urllib.request.urlopen(request, timeout=self.timeout) as response:
                    result = json.loads(response.read().decode("utf-8"))
                content = result["choices"][0]["message"]["content"]
                return validate_section(_extract_json(content), heading, source)
            except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError,
                    KeyError, IndexError, TypeError, ValueError, LLMError) as exc:
                last_error = exc
                if attempt < self.retries:
                    time.sleep(0.4 * (attempt + 1))
        raise LLMError(str(last_error))


def fields_to_markers(fields):
    return "\n\n".join(f"{label}: {fields[key]}" for key, label in FIELDS)


def enrich_corpus(corpus, section_iterator, provider, max_sections=12, warn=print):
    """Enrich concept sections, preserving order and falling back per section.

    section_iterator must return bounded (heading, body) chunks. Quiz, traps and
    lab builders must continue to receive the original corpus.
    """
    sections = list(section_iterator(corpus))
    eligible = [
        i for i, (_, body) in enumerate(sections)
        if len(body) >= 50 and body.strip()
    ]
    enriched = {}
    for index in eligible[:max_sections]:
        heading, body = sections[index]
        try:
            enriched[index] = provider.complete(heading, body[:6000])
        except Exception as exc:
            warn(f"[WARN] LLM fallback for '{heading or 'untitled'}': {exc}")
    if len(eligible) > max_sections:
        warn(f"[WARN] LLM limit reached: {max_sections}/{len(eligible)} sections enriched; rest use source text")

    output = []
    for index, (heading, body) in enumerate(sections):
        if heading:
            output.append("# " + heading)
        output.append(fields_to_markers(enriched[index]) if index in enriched else body)
    return "\n\n".join(part for part in output if part.strip()), len(enriched)
