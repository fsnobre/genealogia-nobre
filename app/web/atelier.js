/* Tema claro ou escuro: segue o sistema até a pessoa escolher; a escolha fica neste navegador. */
(function () {
  "use strict";
  const KEY = "tema", root = document.documentElement;
  const saved = () => { try { return localStorage.getItem(KEY); } catch { return null; } };
  const system = () => matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
  const apply = t => { root.setAttribute("data-theme", t); root.style.colorScheme = t; };
  apply(saved() || system());
  matchMedia("(prefers-color-scheme: dark)").addEventListener("change", () => { if (!saved()) apply(system()); });
  document.addEventListener("click", e => {
    if (!e.target.closest("[data-at-theme-toggle]")) return;
    const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
    try { localStorage.setItem(KEY, next); } catch { /* sem armazenamento, vale só nesta página */ }
    apply(next);
  });
})();
