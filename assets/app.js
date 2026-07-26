(() => {
  "use strict";

  const root = document.documentElement;
  const storageKey = "research-radar-theme";
  const media = window.matchMedia?.("(prefers-color-scheme: light)");

  const preferredTheme = () => {
    try {
      const saved = localStorage.getItem(storageKey);
      if (saved === "light" || saved === "dark") return saved;
    } catch (_) {
      // 저장소가 차단된 환경에서는 OS 설정만 사용한다.
    }
    return media?.matches ? "light" : "dark";
  };

  const setTheme = (theme, persist = false) => {
    root.dataset.theme = theme;
    const button = document.querySelector("[data-theme-toggle]");
    if (button) {
      const next = theme === "dark" ? "라이트" : "다크";
      button.setAttribute("aria-label", `${next} 테마로 전환`);
      button.setAttribute("aria-pressed", String(theme === "light"));
      const icon = button.querySelector(".theme-toggle__icon");
      if (icon) icon.textContent = theme === "dark" ? "☾" : "☀";
    }
    if (persist) {
      try {
        localStorage.setItem(storageKey, theme);
      } catch (_) {
        // 저장 실패는 현재 페이지의 테마 전환을 막지 않는다.
      }
    }
  };

  setTheme(preferredTheme());

  const themeButton = document.querySelector("[data-theme-toggle]");
  themeButton?.addEventListener("click", () => {
    setTheme(root.dataset.theme === "dark" ? "light" : "dark", true);
  });

  const toc = document.querySelector(".toc");
  const tocList = toc?.querySelector("ol");
  const main = document.querySelector("main");
  let headings = [];

  const uniqueId = (base) => {
    let id = base || "section";
    let suffix = 2;
    while (document.getElementById(id)) {
      id = `${base}-${suffix}`;
      suffix += 1;
    }
    return id;
  };

  const slugify = (text) => {
    const slug = text
      .trim()
      .toLowerCase()
      .replace(/[^\p{Letter}\p{Number}]+/gu, "-")
      .replace(/^-+|-+$/g, "");
    return slug || "section";
  };

  if (main && tocList) {
    headings = [...main.querySelectorAll("h2, h3")].filter(
      (heading) => !heading.closest("[data-toc-exclude]")
    );
    tocList.replaceChildren();
    let currentSublist = null;

    headings.forEach((heading) => {
      if (!heading.id) heading.id = uniqueId(slugify(heading.textContent));

      const item = document.createElement("li");
      const link = document.createElement("a");
      link.href = `#${heading.id}`;
      link.textContent = heading.textContent.trim();
      link.dataset.tocTarget = heading.id;
      item.append(link);

      if (heading.tagName === "H2") {
        tocList.append(item);
        currentSublist = document.createElement("ol");
        item.append(currentSublist);
      } else if (currentSublist) {
        currentSublist.append(item);
      } else {
        tocList.append(item);
      }
    });

    toc.hidden = headings.length === 0;
  }

  if (headings.length && "IntersectionObserver" in window) {
    const visible = new Map();
    const activate = () => {
      const candidates = headings.filter((heading) => visible.has(heading.id));
      const active = candidates.at(-1) || headings
        .slice()
        .reverse()
        .find((heading) => heading.getBoundingClientRect().top < 160);
      tocList?.querySelectorAll("a").forEach((link) => {
        const selected = link.dataset.tocTarget === active?.id;
        link.classList.toggle("active", selected);
        if (selected) link.setAttribute("aria-current", "location");
        else link.removeAttribute("aria-current");
      });
    };

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) visible.set(entry.target.id, entry.boundingClientRect.top);
          else visible.delete(entry.target.id);
        });
        activate();
      },
      { rootMargin: "-15% 0px -70% 0px", threshold: [0, 1] }
    );
    headings.forEach((heading) => observer.observe(heading));
  }

  const progress = document.createElement("div");
  progress.id = "reading-progress";
  progress.setAttribute("role", "progressbar");
  progress.setAttribute("aria-label", "읽기 진행률");
  progress.setAttribute("aria-valuemin", "0");
  progress.setAttribute("aria-valuemax", "100");
  document.body.prepend(progress);

  let progressQueued = false;
  const updateProgress = () => {
    const scrollable = document.documentElement.scrollHeight - window.innerHeight;
    const ratio = scrollable > 0 ? Math.min(1, Math.max(0, window.scrollY / scrollable)) : 0;
    const value = Math.round(ratio * 100);
    progress.style.width = `${value}%`;
    progress.setAttribute("aria-valuenow", String(value));
    progressQueued = false;
  };
  const queueProgress = () => {
    if (!progressQueued) {
      progressQueued = true;
      requestAnimationFrame(updateProgress);
    }
  };
  addEventListener("scroll", queueProgress, { passive: true });
  addEventListener("resize", queueProgress);
  updateProgress();

  const semanticMap = document.querySelector("[data-semantic-map]");
  const semanticPanel = document.querySelector("[data-semantic-panel]");
  if (semanticMap && semanticPanel) {
    const panelState = semanticPanel.querySelector("[data-map-state]");
    const panelTitle = semanticPanel.querySelector("[data-map-title]");
    const panelDescription = semanticPanel.querySelector("[data-map-description]");
    const nodes = [...semanticMap.querySelectorAll("[data-map-node]")];

    const showNode = (node) => {
      nodes.forEach((candidate) => {
        candidate.classList.toggle("is-selected", candidate === node);
        candidate.setAttribute("aria-pressed", String(candidate === node));
      });
      if (panelState) {
        panelState.textContent = node.dataset.state;
        panelState.className = `pill map-panel__state ${node.dataset.pill}`;
      }
      if (panelTitle) panelTitle.textContent = node.dataset.title;
      if (panelDescription) panelDescription.textContent = node.dataset.description;
    };

    nodes.forEach((node) => {
      node.addEventListener("mouseenter", () => showNode(node));
      node.addEventListener("focus", () => showNode(node));
      node.addEventListener("click", () => showNode(node));
      node.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
          event.preventDefault();
          showNode(node);
        }
      });
    });

    if (nodes[0]) showNode(nodes[0]);
  }
})();
