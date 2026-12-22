const icons = {
  feather: "M3 21 15 9 M5 19l1-8L14 3a5 5 0 0 1 7 7l-3 3h-5l2.5 2.5L13 18z",
  shield: "M12 2 4 5v6c0 5 3 8 8 11 5-3 8-6 8-11V5z M8 12l3 3 5-6",
  help: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0 M9 9a3 3 0 1 1 4 3c-1 .5-1 1-1 2 M12 17v.1",
  leaf: "M20 3C17 6 8 3 5 10a7 7 0 0 0 10 9c6-4 5-12 5-16z M3 21 14 10",
  briefcase: "M3 7h18v13H3z M8 7V4h8v3 M3 12q9 3 18 0 M12 12v3",
  chat: "M21 11a9 9 0 0 1-13 8l-5 2 1-5a9 9 0 1 1 17-5 M8 10h8 M8 14h5",
  cpu: "M5 5h14v14H5z M9 9h6v6H9z M9 2v3m6-3v3M9 19v3m6-3v3M2 9h3m-3 6h3M19 9h3m-3 6h3",
  down: "m6 9 6 6 6-6",
  edit: "M12 4H4v16h16v-8 M9 15l1-4 9-9 3 3-9 9z M17 4l3 3",
  paste: "M9 5H5v16h14V5h-4 M9 3h6v4H9z M9 12h6m-6 4h4",
  trash: "M3 6h18 M6 6l1 15h10l1-15 M9 6V3h6v3 M10 10v7m4-7v7",
  file: "M5 3h9l5 5v13H5z M14 3v6h5 M9 13h6m-6 4h4",
  arrow: "M3 12h17m-7-7 7 7-7 7",
  spark: "M10 4c1 6 2 8 8 9-6 1-7 3-8 9-1-6-2-8-8-9 6-1 7-3 8-9z M19 2v6m-3-3h6",
  copy: "M8 8h12v13H8z M4 16V3h12",
  lock: "M5 10h14v11H5z M8 10V7a4 4 0 0 1 8 0v3 M12 14v3"
};
for (const item of document.querySelectorAll("[data-icon]")) {
  const path = icons[item.dataset.icon];
  item.insertAdjacentHTML("afterbegin", '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="' + path + '"/></svg>');
}

const el = id => document.getElementById(id);
const draft = el("draft");
const run = el("run");
const statusLine = el("status");
const model = el("model");
const result = el("result");
const highlight = el("highlight");
const tones = document.querySelector("fieldset");
const example = "The implementation of flexible working arrangements has provided employees with the opportunity to manage their schedules more effectively. However, a lack of clear expectations can make it difficult for teams to coordinate their work.";
let current = null;
let busy = false;
let ready = false;

function countWords(text) {
  const count = text.trim() ? text.trim().split(/\s+/).length : 0;
  return count + (count === 1 ? " word" : " words");
}

function refresh() {
  el("sample").hidden = !!draft.value || busy;
  el("clear").disabled = !draft.value || busy;
  el("inputWords").textContent = countWords(draft.value);
  el("count").textContent = draft.value.length.toLocaleString("en-US") + " / 8,000 characters";
  el("outputWords").textContent = countWords(current?.text || "");
  el("empty").hidden = !!current;
  result.hidden = !current;
  highlight.disabled = !current?.changed;
  el("copy").disabled = !current;
  run.disabled = !ready || busy;
  draft.readOnly = busy;
  tones.disabled = busy;
  model.disabled = busy || !ready;
  el("paste").disabled = busy;
}

function resetResult() {
  current = null;
  highlight.checked = false;
  result.replaceChildren();
  statusLine.textContent = "";
  el("hint").textContent = "Your rewrite will appear here.";
  refresh();
}

function showResult() {
  if (!current) return;
  result.replaceChildren();
  for (const [text, changed] of current.highlights) {
    if (changed && highlight.checked) {
      const mark = document.createElement("mark");
      mark.textContent = text;
      result.append(mark);
    } else {
      result.append(text);
    }
  }
}

async function humanize() {
  if (busy || !ready) return;
  if (!draft.value.trim()) {
    statusLine.textContent = "Enter some English text first.";
    draft.focus();
    return;
  }
  const request = {text: draft.value, model: model.value,
                   tone: document.querySelector('input[name="tone"]:checked').value};
  busy = true;
  resetResult();
  const start = Date.now();
  const progress = () => {
    el("hint").textContent = "Rewriting on this computer… " + Math.floor((Date.now() - start) / 1000) + "s";
  };
  progress();
  const timer = setInterval(progress, 1000);
  run.firstChild.textContent = "Rewriting…";
  try {
    const response = await fetch("/rewrite", {
      method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(request)
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    if (!data.changed) {
      el("hint").textContent = data.total
        ? "No suitable rewrite found. Try another model or a shorter passage."
        : "Enter a paragraph of prose. Headings and code are left alone.";
      statusLine.textContent = data.notes.join("\n");
      return;
    }
    current = data;
    showResult();
    const summary = "Rewritten: " + data.changed + " of " + data.total + " passages.";
    statusLine.textContent = [summary, ...data.notes].join("\n");
  } catch (error) {
    el("hint").textContent = error.message || "Could not reach the editor. Please retry.";
  } finally {
    clearInterval(timer);
    run.firstChild.textContent = "Humanize text";
    busy = false;
    refresh();
  }
}

draft.oninput = resetResult;
draft.onkeydown = event => {
  if ((event.ctrlKey || event.metaKey) && event.key === "Enter") {
    event.preventDefault();
    humanize();
  }
};
highlight.onchange = showResult;
run.onclick = humanize;
el("about").onclick = () => el("guide").showModal();
el("sample").onclick = () => {
  draft.value = example;
  resetResult();
  draft.focus();
};
el("clear").onclick = () => {
  draft.value = "";
  resetResult();
  draft.focus();
};
el("paste").onclick = async () => {
  try {
    const text = await navigator.clipboard.readText();
    if (busy) return;
    if (text.length > draft.maxLength) {
      statusLine.textContent = "Your clipboard has more than 8,000 characters. Paste a shorter section.";
      return;
    }
    if (text) {
      draft.value = text;
      resetResult();
    }
  } catch {
    statusLine.textContent = "Use Ctrl+V to paste in the draft.";
  }
  draft.focus();
};
el("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText(current.text);
    el("copy").lastChild.textContent = "Copied!";
    setTimeout(() => el("copy").lastChild.textContent = "Copy text", 1800);
  } catch {
    getSelection().selectAllChildren(result);
    statusLine.textContent = "Press Ctrl+C to copy.";
  }
};

async function init() {
  refresh();
  try {
    const response = await fetch("/models");
    if (response.headers.get("X-Inkwell-Engine") !== "sentence-v1") {
      const link = document.createElement("a");
      link.href = "http://127.0.0.1:8766/";
      link.textContent = "Open the updated editor";
      link.target = "_blank";
      link.rel = "noopener";
      el("hint").replaceChildren("This tab is using an older rewrite engine. ", link,
                                 " or run app.py again.");
      return;
    }
    const models = await response.json();
    model.replaceChildren();
    for (const tag of models) {
      model.add(new Option(tag.startsWith("qwen") ? "Qwen 3 · 4B" : "Gemma 3 · 4B", tag));
    }
    ready = true;
    refresh();
  } catch {
    statusLine.textContent = "Start the editor server and reload to try again.";
  }
}
init();
