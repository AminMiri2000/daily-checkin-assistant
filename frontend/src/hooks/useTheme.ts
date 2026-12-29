import { useEffect, useState } from "react";

export type Theme = "light" | "dark";

const KEY = "theme";

/** Follows the device's setting until the patient picks light or dark. */
export function useTheme() {
  const [theme, setTheme] = useState<Theme>(() => readSaved() ?? deviceTheme());

  useEffect(() => {
    // styles.css picks every colour from this one attribute.
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  const toggle = () => {
    const next = theme === "dark" ? "light" : "dark";
    setTheme(next);
    save(next);
  };

  return { theme, toggle };
}

function deviceTheme(): Theme {
  const prefersDark = window.matchMedia?.(
    "(prefers-color-scheme: dark)",
  ).matches;
  return prefersDark ? "dark" : "light";
}

function readSaved(): Theme | null {
  try {
    const saved = localStorage.getItem(KEY);
    return saved === "light" || saved === "dark" ? saved : null;
  } catch {
    return null;
  }
}

function save(theme: Theme): void {
  try {
    localStorage.setItem(KEY, theme);
  } catch {
    // Nothing to do: the choice then lasts until the page closes.
  }
}
