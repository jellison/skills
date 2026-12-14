const picker = document.querySelector("#style-picker");
const header = document.querySelector("header");
const root = document.documentElement;
picker.value = root.dataset.style;
picker.parentElement.hidden = false;

function measureHeader() {
  root.style.setProperty("--header-height", header.offsetHeight + "px");
}
measureHeader();
new ResizeObserver(measureHeader).observe(header);

function visibleSection() {
  const top = Math.max(0, header.getBoundingClientRect().bottom);
  const atBottom = scrollY + innerHeight >= root.scrollHeight - 1;
  const sections = [...document.querySelectorAll("main > *")];
  if (atBottom) return sections.at(-1);
  return sections.find(section => section.getBoundingClientRect().bottom > top + 2) ?? sections.at(-1);
}

function changeStyle() {
  const current = visibleSection();
  const before = current.getBoundingClientRect();
  const headerEdge = Math.max(0, header.getBoundingClientRect().bottom);
  const progress = Math.max(0, headerEdge - before.top) / before.height;
  picker.value = root.dataset.style = requestedStyle();
  if (!scrollY) return;

  // Keep the same part of the section in view when a grid becomes a list.
  const after = current.getBoundingClientRect();
  const top = Math.max(0, header.getBoundingClientRect().bottom);
  window.scrollBy({ top: after.top + progress * after.height - top, behavior: "instant" });
}

picker.addEventListener("change", () => {
  const url = new URL(location);
  if (picker.value === "vintage") url.searchParams.delete("style");
  else url.searchParams.set("style", picker.value);
  try {
    history.pushState(null, "", url);
    changeStyle();
  } catch (error) {
    if (error.name !== "SecurityError") throw error;
    url.hash = visibleSection().id;
    location.assign(url);
  }
});

window.addEventListener("popstate", () => {
  if (root.dataset.style !== requestedStyle()) changeStyle();
});

const filters = document.querySelector(".filters");
filters.hidden = false;
filters.addEventListener("click", event => {
  const choice = event.target.closest("button");
  if (!choice) return;

  for (const button of filters.querySelectorAll("button")) {
    button.setAttribute("aria-pressed", button === choice);
  }

  const group = choice.dataset.filter;
  for (const card of document.querySelectorAll(".cards li")) {
    card.hidden = group !== "all" && group !== card.dataset.group;
  }
});

function commandRow(command) {
  const row = document.querySelector("#command").content.cloneNode(true);
  const code = row.querySelector("code");
  const label = row.querySelector("span");
  code.textContent = command;
  let reset;
  row.querySelector("button").addEventListener("click", async () => {
    clearTimeout(reset);
    try {
      await navigator.clipboard.writeText(command);
      label.textContent = "Copied";
    } catch {
      // A browser can restrict clipboard access on a locally opened file.
      window.getSelection().selectAllChildren(code);
      label.textContent = "Copy manually";
    }
    reset = setTimeout(() => { label.textContent = "Copy"; }, 2400);
  });
  return row;
}

const dialog = document.querySelector("dialog");
const details = document.querySelector("#details");
const source = dialog.querySelector(".source");

if (dialog.showModal) {
  for (const link of document.querySelectorAll("[data-dialog]")) {
    link.setAttribute("aria-haspopup", "dialog");
    link.addEventListener("click", event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const install = link.dataset.dialog === "install";
      const template = install ? document.querySelector("#install") : link.nextElementSibling;
      document.querySelector("#dialog-title").textContent = install ? "Install plugin" : link.dataset.dialog;
      details.replaceChildren(template.content.cloneNode(true));
      for (const code of details.querySelectorAll(":scope > code")) {
        code.replaceWith(commandRow(code.textContent));
      }
      source.href = link.href;
      source.firstChild.textContent = install ? "Installation guide " : "Read SKILL.md ";
      dialog.showModal();
    });
  }

  dialog.addEventListener("click", event => {
    if (event.target !== dialog) return;
    const bounds = dialog.getBoundingClientRect();
    if (event.clientX < bounds.left || event.clientX > bounds.right ||
        event.clientY < bounds.top || event.clientY > bounds.bottom) dialog.close();
  });
}
