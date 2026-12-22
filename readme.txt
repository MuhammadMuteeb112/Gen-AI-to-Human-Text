Gen AI to Human Text
====================

A local English draft editor that rewrites awkward wording while trying to keep
the original meaning. It uses Ollama on your computer, not a hosted AI API.

Run on Windows
--------------
1. Install Python 3 (tested with 3.12) and start Ollama.
2. Install at least one supported model if it is not already downloaded:
     ollama pull qwen3:4b-instruct-2507-q4_K_M
     ollama pull gemma3:4b-it-q4_K_M
   Select a model you have installed. The menu lists both supported tags.
3. In the project directory, run:
     py app.py
   No third-party Python packages are required. In VS Code you can instead
   open app.py and click Run Python File. The optional VS Code task expects a
   project virtual environment created with: py -m venv .venv
4. The editor opens in Edge, then tries Chrome or the default browser if needed.
   Keep the server running. Use the URL printed in the terminal (normally
   http://127.0.0.1:8765/, or port 8766 if an older editor is still running).
5. Paste English text, select Natural, Professional or Casual and a model.
   Click Humanize text or press Ctrl+Enter. Show changes highlights new words.
   Copy text copies the clean result. Press Ctrl+C in the terminal to stop.

How it works
------------
app.py serves editor.html, editor.css and editor.js on the loopback address.
draft.py groups soft-wrapped lines into paragraphs, keeping list markers,
Markdown headings, blockquotes, pipe-prefixed table lines and fenced code.
Long passages are split at sentence breaks. rewrite.py passes up to 500
characters of context on each side to the chosen local Ollama model. Each
sentence has an ID so the model can read the paragraph as a whole while
returning a separate rewrite for each sentence.
phrasing.py produces a separate rule-based alternative for wordy sentences.
checks.py screens numbers, units, links, quoted spans, selected names and
qualifiers. Unchanged and punctuation-only edits do not count as rewrites.
A narrow equivalence list allows expressions like "in the event that" -> "if"
and negative contractions. Other qualifiers remain conservative.
Sentences of eight or more words must also clear a word-level change threshold.
Only rejected sentences get a second attempt, with specific feedback. The
editor keeps good edits even if another sentence fails. If no edits pass,
the original stays on the left and the right pane explains the problem.
These checks are heuristics, not a semantic verification model.

Limits
------
Drafts can contain up to 8,000 characters. Passages longer than 2,400 characters
without a suitable break are kept unchanged; split them before submitting.
The checks are pattern-based: valid paraphrases may be rejected and changes
in meaning can go undetected. Review names, claims and attribution yourself.
The editor does not score AI authorship or guarantee detector results.

Validation
----------
Run: py -m unittest -v test_rewrite
Run: py benchmark.py (20 synthetic passages on each installed model).
Benchmark results are saved in benchmark-results.json. Rewording and fallback
counts are not quality scores; inspect meaning and readability manually.

Historical benchmark (before the hybrid editor)
------------------------------
The initial improved prompt was run on 20 synthetic samples per model:
Qwen3 changed 15/20 passages (mean 9.2 seconds); Gemma3 changed 13/20
(mean 28.0 seconds). These are edit counts, NOT quality or accuracy scores.
The final prompt and an additional "unable to" equivalence were then retested
on cases 3, 4 and 14. Each saved result includes its development stage.
Known limitation: both models can infer an unstated actor, such as assuming
Sara sent a report merely because she reviewed it. Pattern checks do not catch
this. Prompt instructions reduce neither all attribution errors nor all omissions.
Use human review; a semantic verification stage is a future improvement.
