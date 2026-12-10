(() => {
  const storageKey = "kanban-appearance";
  const styles = ["sticky-notes", "ledger", "metro", "night-grid", "soft-studio"];
  const root = document.documentElement;

  try {
    const saved = localStorage.getItem(storageKey);
    if (styles.includes(saved)) {
      root.dataset.appearance = saved;
    }
  } catch {
    // The current page can still switch styles when storage is unavailable.
  }

  document.addEventListener("DOMContentLoaded", () => {
    const picker = document.getElementById("appearance");
    const trigger = picker.querySelector("summary");
    const options = picker.querySelectorAll("button[data-style]");

    function selectStyle(style) {
      root.dataset.appearance = style;
      for (const option of options) {
        const selected = option.dataset.style === style;
        option.setAttribute("aria-pressed", String(selected));
        if (selected) {
          trigger.setAttribute("aria-label", `Appearance style, ${option.textContent.trim()}`);
        }
      }
    }

    function closePicker() {
      picker.open = false;
      trigger.focus({ preventScroll: true });
    }

    selectStyle(root.dataset.appearance);
    picker.hidden = false;

    picker.addEventListener("click", (event) => {
      const option = event.target.closest("button[data-style]");
      if (!option) {
        return;
      }
      selectStyle(option.dataset.style);
      try {
        localStorage.setItem(storageKey, option.dataset.style);
      } catch {
        // Keep the selected style for this page.
      }
      closePicker();
    });

    document.addEventListener("click", (event) => {
      if (picker.open && !picker.contains(event.target)) {
        picker.open = false;
      }
    });

    picker.addEventListener("focusout", (event) => {
      if (event.relatedTarget && !picker.contains(event.relatedTarget)) {
        picker.open = false;
      }
    });

    picker.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && picker.open) {
        event.preventDefault();
        closePicker();
      }
    });
  });
})();
