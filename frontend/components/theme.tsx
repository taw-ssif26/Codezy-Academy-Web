"use client";
import { useEffect, useState } from "react";
type Theme = "light" | "dark" | "effects";
const themes: { id: Theme; label: string; icon: string }[] = [
  { id: "dark", label: "Dark", icon: "☾" },
  { id: "light", label: "Light", icon: "☼" },
  { id: "effects", label: "Effects", icon: "›_" },
];
export function ThemeSelector() {
  const [theme, setTheme] = useState<Theme>("light");
  useEffect(() => { const t = document.documentElement.dataset.theme; if (t === "light" || t === "dark" || t === "effects") setTheme(t); }, []);
  function change(value: Theme) { setTheme(value); document.documentElement.dataset.theme = value; try { localStorage.setItem("codezy-theme", value); } catch { /* no storage needed to switch */ } }
  return <div className="mode-switch" role="group" aria-label="Appearance mode">{themes.map(t => <button key={t.id} type="button" title={`${t.label} mode`} aria-label={`${t.label} mode`} aria-pressed={theme === t.id} onClick={() => change(t.id)} className={theme === t.id ? "mode-button selected" : "mode-button"}>{t.icon}</button>)}</div>;
}
