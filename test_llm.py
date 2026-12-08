"""Checks for optional LLM enrichment. No network or API key is used."""
import json
import os
import sys
import tempfile
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cli import main as cli_main, iter_section_chunks, split_sections
from llm import (
    LLMError,
    OpenAICompatibleProvider,
    _extract_json,
    enrich_corpus,
    validate_section,
)

FAILURES = []


def check(name, ok):
    print(f"  {'PASS' if ok else 'FAIL'}  {name}")
    if not ok:
        FAILURES.append(name)


SOURCE = "The event loop delegates I/O. Blocking code stops progress."
HEADING = "Event Loop"
VALID = {
    "heading": HEADING,
    "eli5": "It lets other work happen while I/O waits.",
    "analogy": "Like a waiter handing an order to the kitchen.",
    "under_hood": "The event loop delegates I/O.",
    "where_breaks": "Blocking code stops progress.",
    "teach_back": "Delegated I/O keeps the loop moving.",
    "source_excerpt": "The event loop delegates I/O.",
}

print("response validation")
fields = validate_section(VALID, HEADING, SOURCE)
check("valid structured response accepted", fields["under_hood"] == "The event loop delegates I/O.")
check("fenced JSON accepted", _extract_json("```json\n" + json.dumps(VALID) + "\n```") == VALID)
for name, mutate in (
    ("wrong heading rejected", lambda d: d.update(heading="Other")),
    ("missing field rejected", lambda d: d.pop("eli5")),
    ("ungrounded excerpt rejected", lambda d: d.update(source_excerpt="This sentence is not in the source.")),
):
    data = dict(VALID)
    mutate(data)
    try:
        validate_section(data, HEADING, SOURCE)
        ok = False
    except LLMError:
        ok = True
    check(name, ok)

print("\ncorpus enrichment and fallback")
CORPUS = "# Event Loop\n\n" + SOURCE + "\n\n# Middleware\n\nEach middleware receives req, res, next. Calling next() passes control onward."


class FakeProvider:
    def complete(self, heading, source):
        if heading == "Middleware":
            raise LLMError("simulated failure")
        return dict(VALID)


enriched, count = enrich_corpus(CORPUS, split_sections, FakeProvider(), max_sections=12, warn=lambda _: None)
check("one section enriched", count == 1)
check("source order preserved", enriched.index("# Event Loop") < enriched.index("# Middleware"))
check("markers generated for enriched section", "ELI5: It lets other work happen" in enriched)
check("failed section falls back to source", "Each middleware receives req, res, next." in enriched)

limited, limited_count = enrich_corpus(CORPUS, split_sections, FakeProvider(), max_sections=0, warn=lambda _: None)
check("zero section limit makes no provider changes", limited_count == 0 and limited == CORPUS)

LONG_CORPUS = "# Long Chapter\n\n" + ("Database transactions preserve consistency. " * 300)


class GroundedProvider:
    def complete(self, heading, source):
        data = dict(VALID)
        data["heading"] = heading
        data["source_excerpt"] = source[:80]
        return data


long_enriched, long_count = enrich_corpus(
    LONG_CORPUS,
    lambda text: iter_section_chunks(text, max_chars=1000, strip_questions=True),
    GroundedProvider(),
    max_sections=50,
    warn=lambda _: None,
)
check("sections over 8000 chars are enriched in chunks", long_count > 1)
check("AI chunk continuation headings preserved", "Long Chapter (part 2/" in long_enriched)

print("\nprovider transport")
payload = {"choices": [{"message": {"content": json.dumps(VALID)}}]}


class FakeResponse:
    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(payload).encode("utf-8")


config = {"api_key": "test-key", "base_url": "http://provider.test/v1", "model": "test-model"}
with patch("llm.urllib.request.urlopen", return_value=FakeResponse()) as request:
    result = OpenAICompatibleProvider(config, retries=0).complete(HEADING, SOURCE)
    sent = request.call_args.args[0]
check("provider parses chat completion", result["eli5"] == VALID["eli5"])
check("provider uses configured endpoint", sent.full_url == "http://provider.test/v1/chat/completions")
check("provider uses configured model", json.loads(sent.data.decode("utf-8"))["model"] == "test-model")

print("\nCLI integration")
CLI_CORPUS = CORPUS + """

Question 1: What stops event-loop progress?
A) Delegated I/O
B) Blocking code
Answer: B
"""
with tempfile.TemporaryDirectory() as tmp:
    source_path = os.path.join(tmp, "source.md")
    output_path = os.path.join(tmp, "guide.html")
    with open(source_path, "w", encoding="utf-8") as handle:
        handle.write(CLI_CORPUS)
    argv = ["cli.py", source_path, "--mode", "B", "--llm", "--output", output_path]
    with patch.dict(os.environ, {"RESUME_PDF_LLM_API_KEY": "test-key"}), \
         patch.object(sys, "argv", argv), \
         patch("llm.OpenAICompatibleProvider.complete", return_value=dict(VALID)):
        cli_main()
    generated = open(output_path, encoding="utf-8").read()
check("CLI renders enriched level prose", VALID["eli5"] in generated)
check("CLI keeps quiz from original source", "What stops event-loop progress?" in generated)
check("CLI output has no leftover placeholders", "{traps}" not in generated and "{levels}" not in generated)

print()
if FAILURES:
    print(f"{len(FAILURES)} FAILURE(S): " + ", ".join(FAILURES))
    sys.exit(1)
print("LLM checks passed.")
