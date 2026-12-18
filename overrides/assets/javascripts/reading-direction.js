(() => {
  const toolbar = document.querySelector(".reading-direction");
  const content = document.querySelector(".reading-content");
  if (!toolbar || !content) return;

  const modes = ["auto", "ltr", "rtl"];
  const buttons = toolbar.querySelectorAll("button[data-reading-mode]");
  const preference = `doc-viewer:direction:${document.documentElement.lang}:${content.dataset.readingSiteMode}`;
  const paragraphs = [...content.querySelectorAll(
    "p, h1, h2, h3, h4, h5, h6, li, dt, dd, th, td, summary, figcaption"
  )].filter(element => {
    const explicit = element.closest("[dir]:not(.reading-content), pre, .mermaid");
    return !content.contains(explicit);
  });
  const authoredDirection = content.getAttribute("dir");

  function setDirection(mode) {
    if (mode === "auto") {
      if (authoredDirection) content.setAttribute("dir", authoredDirection);
      else content.removeAttribute("dir");
    } else {
      content.setAttribute("dir", mode);
    }

    for (const paragraph of paragraphs) {
      if (mode === "auto") paragraph.setAttribute("dir", "auto");
      else paragraph.removeAttribute("dir");
    }
    for (const button of buttons) {
      button.setAttribute("aria-pressed", String(button.dataset.readingMode === mode));
    }
  }

  let mode;
  try {
    mode = localStorage.getItem(preference);
  } catch {
    // Reading controls also work with browser storage disabled.
  }
  setDirection(modes.includes(mode) ? mode : content.dataset.readingDefault);
  for (const button of buttons) {
    button.addEventListener("click", () => {
      const mode = button.dataset.readingMode;
      setDirection(mode);
      try {
        localStorage.setItem(preference, mode);
      } catch {
        // The current page already has the selected direction.
      }
    });
  }
  toolbar.hidden = false;
})();
