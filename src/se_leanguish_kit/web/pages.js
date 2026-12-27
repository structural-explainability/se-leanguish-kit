// pages.js: read one Lean file, and follow any listed name to its own entry.
// REQ: The Lean, the description, and the reading stay in separate, labeled rows.
// REQ: Every word on a page comes from its source. Only the line breaks are added here.

const main = document.getElementById("page");
const root = main.dataset.root;
const entries = LEANGUISH.entries;
const here = main.dataset.source;
const overview = LEANGUISH.overview;

function el(tag, parent, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  if (parent) parent.append(node);
  return node;
}

function button(parent, text, className, onclick) {
  const node = el("button", parent, text, className);
  node.type = "button";
  node.onclick = onclick;
  return node;
}

function address(source) {
  return root + source.replace(/\.lean$/, ".html").split("/").map(encodeURIComponent).join("/");
}

// Return to the word that was pressed, and mark it for a moment.
function returnTo(link) {
  link.scrollIntoView({ block: "center" });
  link.focus({ preventScroll: true });
  link.classList.add("spot");
  setTimeout(() => link.classList.remove("spot"), 1600);
}

// Show text, and turn each name that Lean resolved into a button.
function withLinks(parent, text, place) {
  const words = Object.keys(place.links).filter((w) => !place.trail.includes(place.links[w]));
  if (!words.length) return parent.append(text);
  words.sort((a, b) => b.length - a.length);
  const any = words.map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|");
  // WHY: A period can end a sentence or continue a name.
  const pattern = new RegExp(`(?<![\\p{L}\\p{N}_.'])(?:${any})(?![\\p{L}\\p{N}_'!?]|\\.[\\p{L}_])`, "gu");
  let start = 0;
  for (const found of text.matchAll(pattern)) {
    parent.append(text.slice(start, found.index));
    start = found.index + found[0].length;
    const link = button(parent, found[0], "link", () => follow(link, place.links[found[0]], place));
    link.setAttribute("aria-expanded", "false");
  }
  parent.append(text.slice(start));
}

// Open an entry under the reading. One path is open at a time, so the page stays short.
function follow(link, name, place) {
  const open = place.slot.firstElementChild;
  const same = open && open.link === link;
  if (open) open.hide(same);
  if (same) return;
  const box = el("section", place.slot, undefined, "inside");
  box.link = link;
  box.hide = (back) => {
    box.remove();
    link.setAttribute("aria-expanded", "false");
    if (back) returnTo(link);
  };
  link.setAttribute("aria-expanded", "true");
  const header = el("header", box);
  const trail = el("nav", header, undefined, "trail");
  trail.setAttribute("aria-label", "Path to this name");
  place.trail.forEach((step, index) => {
    button(trail, index ? entries[step].short : "Start", "", () => {
      let target = box;
      for (let up = place.trail.length - 1 - index; up > 0; up--) {
        target = target.parentElement.closest(".inside");
      }
      target.hide(true);
    });
    el("span", trail, "›");
  });
  el("b", trail, entries[name].short);
  button(header, "Hide", "hide", () => box.hide(true));
  sources(box, name, place.trail);
  box.scrollIntoView({ block: "nearest" });
}

// Show a reading. Each square bracket that Leanguish adds starts a new line.
function reading(parent, text, place) {
  let current = parent;
  for (const piece of text.split(/(?=\[)|(?<=\])(?=[^\].])/)) {
    if (piece.startsWith("[")) current = el("div", current);
    withLinks(current, piece, place);
    for (const _ of piece.matchAll(/\]/g)) {
      if (current !== parent) current = current.parentElement;
    }
  }
}

function row(parent, label) {
  const section = el("section", parent, undefined, "source");
  el("h3", section, label);
  return el("div", section);
}

function more(parent, label) {
  const details = el("details", parent, undefined, "more");
  el("summary", details, label);
  return details;
}

function sources(parent, name, trail) {
  const entry = entries[name];
  const slot = document.createElement("div");
  const place = { links: entry.links, trail: [...trail, name], slot };
  if (entry.description) el("p", row(parent, "Description"), entry.description);
  const words = row(parent, "Leanguish");
  if (entry.reading) {
    reading(el("div", words, undefined, "reading"), entry.reading, place);
    if (entry.about.length) {
      const list = el("ul", more(words, "What each name is"));
      for (const text of entry.about) withLinks(el("li", list), text, place);
    }
  } else {
    el("p", words, "Not yet available.", "none");
    if (entry.reason) el("p", more(words, "Reason"), entry.reason, "none");
  }
  words.append(slot);
  if (entry.lean) {
    const lean = row(parent, "Lean");
    withLinks(el("pre", lean), entry.lean, place);
    if (entry.proof) el("pre", more(lean, "Proof"), entry.proof);
  }
  const path = el("p", parent, undefined, "path");
  if (entry.source === here) path.textContent = entry.source;
  else el("a", path, entry.source).href = `${address(entry.source)}#${encodeURIComponent(entry.short)}`;
}

function counts(list) {
  return `${list.length} ${list.length === 1 ? "entry" : "entries"}, ${list.filter((e) => e.reading).length} with a reading`;
}

const files = new Map();
for (const [name, entry] of Object.entries(entries)) {
  if (!files.has(entry.source)) files.set(entry.source, []);
  files.get(entry.source).push({ name, ...entry });
}

// REQ: The star is decoration. The words beside it carry the meaning.
function mark(parent, name) {
  const label = overview.start.includes(name) ? "Start here"
    : overview.highlight.includes(name) ? "Highlighted" : "";
  if (!label) return;
  const note = el("span", parent, undefined, "mark");
  el("span", note, "★", "star").setAttribute("aria-hidden", "true");
  note.append(` ${label}`);
}

// Show one entry, closed. Opening it shows its sources.
function listing(name) {
  const entry = entries[name];
  const details = el("details", main, undefined, "entry");
  details.id = entry.short;
  const summary = el("summary", details);
  const label = el("span", summary, undefined, "label");
  el("span", label, entry.short, "name");
  mark(label, name);
  el("span", summary, `${entry.kind} · ${entry.reading ? "reading" : "not yet available"}`, entry.reading ? "kind read" : "kind");
  el("span", summary, entry.description, "about");
  details.addEventListener("toggle", () => sources(details, name, []), { once: true });
}

function theories(heading, note, items) {
  if (!items.length) return;
  el("h2", main, heading);
  el("p", main, note, "note");
  const list = el("ul", main);
  for (const item of items) el("a", el("li", list), item.title).href = item.url;
}

function contents() {
  el("h1", main, LEANGUISH.repository);
  for (const text of overview.introduction) el("p", main, text, "introduction");
  const guide = el("p", main);
  el("a", guide, "Introduction to the theories and how to read these pages").href = overview.guide;
  if (overview.start.length) {
    el("h2", main, "Start here");
    overview.start.forEach(listing);
  }
  if (overview.highlight.length) {
    el("h2", main, "Also highlighted");
    overview.highlight.forEach(listing);
  }
  theories("Builds on", "The Lean source depends on these theories.", overview.buildsOn);
  theories("Related theories", "The repository manifest declares these. The Lean source does not depend on them.", overview.related);
  el("h2", main, "Lean files");
  el("p", main, `${counts(Object.values(entries))}. Choose a Lean file to read.`);
  let folder;
  let list;
  for (const [source, items] of files) {
    const parts = source.split("/");
    const file = parts.pop();
    if (parts.join(" / ") !== folder) {
      folder = parts.join(" / ");
      el("h3", main, folder || LEANGUISH.repository);
      list = el("ul", main, undefined, "files");
    }
    const line = el("li", list);
    el("a", line, file.replace(/\.lean$/, "")).href = address(source);
    el("span", line, counts(items), "kind");
  }
}

function steps() {
  const nav = el("nav", main, undefined, "steps");
  nav.setAttribute("aria-label", "Files");
  const order = [...files.keys()];
  const at = order.indexOf(here);
  const title = (source) => source.split("/").pop().replace(/\.lean$/, "");
  if (order[at - 1]) el("a", nav, `‹ ${title(order[at - 1])}`).href = address(order[at - 1]);
  el("a", nav, "All files").href = `${root}index.html`;
  if (order[at + 1]) el("a", nav, `${title(order[at + 1])} ›`).href = address(order[at + 1]);
}

function file() {
  const items = files.get(here);
  steps();
  el("p", main, here.split("/").slice(0, -1).join(" / "), "path");
  el("h1", main, here.split("/").pop().replace(/\.lean$/, ""));
  el("p", main, `${counts(items)}, in the order of the Lean file. Open one, then follow any underlined name. Hide returns to the word you pressed.`);
  for (const entry of items) listing(entry.name);
  steps();
  const jump = () => {
    const target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
    if (!target || !target.classList.contains("entry")) return;
    target.open = true;
    target.scrollIntoView();
  };
  addEventListener("hashchange", jump);
  jump();
}

if (here) file();
else contents();
