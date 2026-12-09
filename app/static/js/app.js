"use strict";

document.addEventListener("submit", (event) => {
  const message = event.target.dataset.confirm;
  if (message && !window.confirm(message)) {
    event.preventDefault();
  }
});

// Drag a note onto another lane to move it. The arrow buttons on each
// note do the same without a mouse.

let dragged = null;

document.addEventListener("dragstart", (event) => {
  const note = event.target.closest?.(".note[data-move-url]");
  if (!note) {
    return;
  }
  dragged = note;
  event.dataTransfer.effectAllowed = "move";
  event.dataTransfer.setData("text/plain", note.id);
  window.requestAnimationFrame(() => note.classList.add("is-dragging"));
});

document.addEventListener("dragend", () => {
  dragged?.classList.remove("is-dragging");
  dragged = null;
  document
    .querySelectorAll(".column.is-drop-target")
    .forEach((column) => column.classList.remove("is-drop-target"));
});

function dropLane(event) {
  const column = event.target.closest?.(".column[data-lane-id]");
  if (!dragged || !column) {
    return null;
  }
  return column.dataset.laneId === dragged.dataset.laneId ? null : column;
}

document.addEventListener("dragover", (event) => {
  const column = dropLane(event);
  document.querySelectorAll(".column.is-drop-target").forEach((other) => {
    if (other !== column) {
      other.classList.remove("is-drop-target");
    }
  });
  if (column) {
    event.preventDefault();
    event.dataTransfer.dropEffect = "move";
    column.classList.add("is-drop-target");
  }
});

document.addEventListener("drop", (event) => {
  const column = dropLane(event);
  if (!column) {
    return;
  }
  event.preventDefault();
  const form = document.createElement("form");
  form.method = "post";
  form.action = dragged.dataset.moveUrl;
  const lane = document.createElement("input");
  lane.type = "hidden";
  lane.name = "lane_id";
  lane.value = column.dataset.laneId;
  const csrf = document.createElement("input");
  csrf.type = "hidden";
  csrf.name = "csrf_token";
  csrf.value = document.querySelector('meta[name="csrf-token"]').content;
  form.append(lane, csrf);
  document.body.append(form);
  form.submit();
});

document.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-copy]");
  if (!button) {
    return;
  }
  const text = document.querySelector(button.dataset.copy).textContent;
  await navigator.clipboard.writeText(text.trim());
  button.textContent = "Copied";
});

document.addEventListener("keydown", (event) => {
  if (event.key !== "/" || event.ctrlKey || event.metaKey || event.altKey) {
    return;
  }
  if (event.target.closest("input, textarea, select, [contenteditable]")) {
    return;
  }
  const search = document.getElementById("q");
  if (search) {
    event.preventDefault();
    search.focus();
    search.select();
  }
});
