const find = (selector) => document.querySelector(selector);
const query = find("#query");
const choices = find("#cases");
const status = find("#status");
const currency = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
const modes = {
  lexical: ["Lexical", "PostgreSQL full-text search and exact SKU matching"],
  semantic: ["Semantic", "MiniLM embeddings ranked by cosine similarity"],
  hybrid: ["Hybrid", "Reciprocal rank fusion with exact SKU priority"],
};

function appendText(parent, tag, text, css = "") {
  const element = document.createElement(tag);
  element.textContent = text;
  if (css) element.className = css;
  parent.append(element);
  return element;
}

function render(data) {
  const columns = Object.entries(modes).map(([key, [title, hint]]) => {
    const column = find("#column").content.firstElementChild.cloneNode(true);
    column.dataset.mode = key;
    column.querySelector("h2").textContent = title;
    column.querySelector(".description").textContent = hint;
    column.querySelector(".score").textContent = data.ndcg_at_5
      ? "nDCG@5 " + data.ndcg_at_5[key].toFixed(2) : "";
    const list = column.querySelector("ol");
    data.results[key].forEach((product, index) => {
      const row = appendText(list, "li", "");
      const top = appendText(row, "div", "", "itemhead");
      appendText(top, "code", String(index + 1).padStart(2, "0") + " / " + product.sku);
      appendText(top, "span", currency.format(product.cents / 100));
      appendText(row, "h3", product.title);
      appendText(row, "p", product.description);
      const tags = appendText(row, "div", "", "tags");
      appendText(tags, "small", product.category);
      if (product.sources) {
        const origins = Object.entries(product.sources).map(([mode, rank]) => `${modes[mode][0]} #${rank}`);
        appendText(tags, "small", origins.join(" · "));
      }
      if (data.relevance?.[product.sku]) appendText(tags, "small", "Relevant", "match");
    });
    if (!list.children.length) appendText(list, "li", "No lexical matches for this query.", "empty");
    return column;
  });
  find("#columns").replaceChildren(...columns);
}

let latest;
async function compare() {
  const value = query.value.trim();
  if (!value) {
    status.textContent = "Enter a query to compare rankings.";
    return;
  }
  latest?.abort();
  const controller = new AbortController();
  latest = controller;
  status.textContent = "Comparing rankings…";
  try {
    const url = "/api/search?" + new URLSearchParams({ q: value });
    const response = await fetch(url, { signal: controller.signal });
    if (!response.ok) throw new Error("Search unavailable. Try again.");
    const data = await response.json();
    render(data);
    status.textContent = `Compared in ${data.elapsed_ms} ms` + (data.relevance ? " · Judged evaluation query" : "");
  } catch (error) {
    if (!controller.signal.aborted) status.textContent = error.message;
  }
}

find("#search").addEventListener("submit", (event) => {
  event.preventDefault();
  choices.value = Array.from(choices.options).some(option => option.value === query.value.trim()) ? query.value.trim() : "";
  void compare();
});
choices.addEventListener("change", () => {
  if (!choices.value) return;
  query.value = choices.value;
  void compare();
});
query.value = "block out train rumble during a commute";
void compare();
fetch("/api/cases").then(r => {
  if (!r.ok) throw new Error();
  return r.json();
}).then(cases => {
  for (const item of cases) {
    const option = document.createElement("option");
    option.value = item.query;
    option.textContent = item.kind + " · " + item.query;
    choices.append(option);
  }
  choices.value = query.value;
}).catch(() => {
  choices.options[0].textContent = "Evaluation queries unavailable";
});
