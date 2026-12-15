// Apply the saved appearance before styles load, without an inline CSP exception.
(() => {
  const key = "bili-cc.theme";
  const system = matchMedia("(prefers-color-scheme: dark)");
  const color = document.querySelector('meta[name="theme-color"]');
  let theme = "system";
  try {
    const saved = localStorage.getItem(key);
    if (saved === "light" || saved === "dark") theme = saved;
  } catch { /* Use the system setting when storage is unavailable. */ }

  function apply() {
    document.documentElement.dataset.theme = theme;
    const dark = theme === "dark" || (theme === "system" && system.matches);
    color.content = dark ? "#101010" : "#eeeeee";
  }
  apply();
  system.addEventListener("change", apply);
  document.addEventListener("DOMContentLoaded", () => {
    const select = document.getElementById("theme");
    select.value = theme;
    const updateTitle = () => { select.title = `外观主题：${select.selectedOptions[0].text}`; };
    updateTitle();
    select.addEventListener("change", () => {
      theme = select.value;
      apply();
      updateTitle();
      try { localStorage.setItem(key, theme); } catch { /* Keep this tab’s choice. */ }
    });
  });
})();
