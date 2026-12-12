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
   You can also open http://127.0.0.1:8765/ manually. Keep the server running.
5. Paste English text, select a model, click Humanize text, compare the two
   drafts, and copy the result. Press Ctrl+C in the server terminal to stop.

How it works
------------
app.py and editor.html serve the browser interface on the loopback address.
draft.py separates editable lines from formatting, keeping list markers,
Markdown headings, blockquotes, pipe-prefixed table lines and fenced code.
rewrite.py sends one editable line at a time with up to 900 characters of
the preceding editable line as context. local_model.py calls the selected
model through Ollama at 127.0.0.1:11434. checks.py compares numbers, selected
units, URLs, quoted spans, and qualifiers such as "unless" and "up to".
If a check fails, the editor retries once; if it fails again, the original line
is kept and the interface explains why.

Limits
------
Drafts can contain up to 8,000 characters. Editable lines longer than 2,400
characters are kept unchanged; split them before submitting to rewrite them.
The checks are pattern-based: valid paraphrases may be rejected and changes
in meaning can go undetected. Review names, claims and attribution yourself.
The editor does not score AI authorship or guarantee detector results.
