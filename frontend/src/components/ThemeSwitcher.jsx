import React, { useState, useEffect, useRef } from "react";

export const PRESET_THEMES = [
  { id: "amber", name: "Amber (Default)", icon: "🟠", accent: "#f28a24", bg: "#141414", surface: "#1b1b1b" },
  { id: "black", name: "Black (Midnight)", icon: "⚫", accent: "#f4f4f5", bg: "#09090b", surface: "#121215" },
  { id: "blue", name: "Blue (Oceanic)", icon: "🔵", accent: "#3b82f6", bg: "#070d19", surface: "#0b1528" },
  { id: "emerald", name: "Emerald", icon: "🟢", accent: "#10b981", bg: "#04120b", surface: "#091e14" },
  { id: "purple", name: "Cyber Violet", icon: "🟣", accent: "#a855f7", bg: "#0e0919", surface: "#160e26" },
];

export const ACCENT_SWATCHES = [
  "#3b82f6", // Blue
  "#f28a24", // Amber
  "#10b981", // Emerald
  "#a855f7", // Violet
  "#ef4444", // Crimson
  "#06b6d4", // Cyan
  "#ec4899", // Rose
  "#eab308", // Gold
  "#ffffff", // Clean White
  "#64748b", // Slate
];

export function applyTheme(themeId, customAccent = null, customBg = null) {
  const root = document.documentElement;
  root.setAttribute("data-theme", themeId);
  localStorage.setItem("campuseye_theme_id", themeId);

  if (themeId === "custom" && customAccent) {
    root.style.setProperty("--accent", customAccent);
    root.style.setProperty("--accent-bright", customAccent);
    root.style.setProperty("--accent-soft", `${customAccent}26`);
    localStorage.setItem("campuseye_custom_accent", customAccent);
    if (customBg) {
      root.style.setProperty("--bg", customBg);
      localStorage.setItem("campuseye_custom_bg", customBg);
    }
  } else {
    // Clear inline overrides so CSS class variables apply cleanly
    root.style.removeProperty("--accent");
    root.style.removeProperty("--accent-bright");
    root.style.removeProperty("--accent-soft");
    root.style.removeProperty("--bg");
  }
}

export function initSavedTheme() {
  const savedTheme = localStorage.getItem("campuseye_theme_id") || "amber";
  const savedAccent = localStorage.getItem("campuseye_custom_accent");
  const savedBg = localStorage.getItem("campuseye_custom_bg");
  applyTheme(savedTheme, savedAccent, savedBg);
}

export default function ThemeSwitcher({ className = "" }) {
  const [currentTheme, setCurrentTheme] = useState(() => localStorage.getItem("campuseye_theme_id") || "amber");
  const [customColor, setCustomColor] = useState(() => localStorage.getItem("campuseye_custom_accent") || "#3b82f6");
  const [customBg, setCustomBg] = useState(() => localStorage.getItem("campuseye_custom_bg") || "#09090b");
  const [open, setOpen] = useState(false);
  const menuRef = useRef(null);

  useEffect(() => {
    initSavedTheme();
  }, []);

  useEffect(() => {
    const handleOutsideClick = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) {
        setOpen(false);
      }
    };
    if (open) document.addEventListener("mousedown", handleOutsideClick);
    return () => document.removeEventListener("mousedown", handleOutsideClick);
  }, [open]);

  const selectPreset = (themeId) => {
    setCurrentTheme(themeId);
    applyTheme(themeId);
  };

  const selectCustomAccent = (hex) => {
    setCustomColor(hex);
    setCurrentTheme("custom");
    applyTheme("custom", hex, customBg);
  };

  const selectCustomBg = (bgHex) => {
    setCustomBg(bgHex);
    setCurrentTheme("custom");
    applyTheme("custom", customColor, bgHex);
  };

  const resetTheme = () => {
    setCurrentTheme("amber");
    applyTheme("amber");
    setOpen(false);
  };

  return (
    <div className={`theme-switcher-wrapper ${className}`} ref={menuRef} style={{ position: "relative" }}>
      <div className="theme-nav-bar" title="Change CampusEye color theme">
        <button
          type="button"
          className={`theme-pill-btn ${currentTheme === "black" ? "active" : ""}`}
          onClick={() => selectPreset("black")}
          title="Switch to Midnight Black theme"
        >
          <span>⚫</span> Black
        </button>

        <button
          type="button"
          className={`theme-pill-btn ${currentTheme === "blue" ? "active" : ""}`}
          onClick={() => selectPreset("blue")}
          title="Switch to Oceanic Blue theme"
        >
          <span>🔵</span> Blue
        </button>

        <button
          type="button"
          className={`theme-pill-btn ${open || !["black", "blue"].includes(currentTheme) ? "active" : ""}`}
          onClick={() => setOpen(!open)}
          title="Open Color Palette & Custom Themes"
          style={{ padding: "4px 8px" }}
        >
          <span>🎨</span> Palette {open ? "▲" : "▼"}
        </button>
      </div>

      {open && (
        <div className="theme-palette-modal">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
            <strong style={{ fontSize: "13px", color: "var(--strong)" }}>Theme & Color Palette</strong>
            <button
              type="button"
              onClick={() => setOpen(false)}
              style={{ border: 0, background: "none", color: "var(--muted)", fontSize: "16px", cursor: "pointer" }}
            >
              ✕
            </button>
          </div>

          <div style={{ fontSize: "11px", color: "var(--muted)", marginBottom: 8 }}>Preset Themes:</div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "6px", marginBottom: 14 }}>
            {PRESET_THEMES.map((theme) => (
              <button
                key={theme.id}
                type="button"
                onClick={() => selectPreset(theme.id)}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "7px",
                  padding: "7px 10px",
                  borderRadius: "7px",
                  border: currentTheme === theme.id ? `2px solid ${theme.accent}` : "1px solid var(--line)",
                  background: currentTheme === theme.id ? "rgba(255,255,255,0.08)" : "var(--surface-2)",
                  color: "var(--strong)",
                  fontSize: "11px",
                  cursor: "pointer",
                  textAlign: "left",
                }}
              >
                <span>{theme.icon}</span>
                <span style={{ flex: 1, fontWeight: currentTheme === theme.id ? 700 : 500 }}>{theme.name}</span>
                <span
                  style={{
                    width: "12px",
                    height: "12px",
                    borderRadius: "50%",
                    backgroundColor: theme.accent,
                    display: "inline-block",
                  }}
                />
              </button>
            ))}
          </div>

          <div style={{ fontSize: "11px", color: "var(--muted)", marginBottom: 6 }}>Custom Accent Color Palette:</div>
          <div className="palette-swatches">
            {ACCENT_SWATCHES.map((hex) => (
              <button
                key={hex}
                type="button"
                className={`palette-swatch-btn ${currentTheme === "custom" && customColor.toLowerCase() === hex.toLowerCase() ? "active" : ""}`}
                style={{ backgroundColor: hex }}
                onClick={() => selectCustomAccent(hex)}
                title={`Select ${hex}`}
              >
                {currentTheme === "custom" && customColor.toLowerCase() === hex.toLowerCase() ? "✓" : ""}
              </button>
            ))}
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 10, margin: "10px 0 14px" }}>
            <label style={{ fontSize: "11px", color: "var(--muted)", flex: 1 }}>
              Pick custom color:
            </label>
            <input
              type="color"
              value={customColor}
              onChange={(e) => selectCustomAccent(e.target.value)}
              style={{
                width: "42px",
                height: "30px",
                padding: "0",
                border: "1px solid var(--line-strong)",
                borderRadius: "6px",
                cursor: "pointer",
                background: "transparent",
              }}
            />
            <span style={{ fontSize: "11px", fontFamily: "monospace", color: "var(--strong)" }}>{customColor}</span>
          </div>

          <div style={{ fontSize: "11px", color: "var(--muted)", marginBottom: 6 }}>Background Tone:</div>
          <div style={{ display: "flex", gap: "6px", marginBottom: 14 }}>
            {[
              { label: "OLED Black", bg: "#000000" },
              { label: "Midnight", bg: "#09090b" },
              { label: "Deep Navy", bg: "#070d19" },
              { label: "Charcoal", bg: "#141414" },
            ].map((b) => (
              <button
                key={b.bg}
                type="button"
                onClick={() => selectCustomBg(b.bg)}
                style={{
                  flex: 1,
                  padding: "5px 4px",
                  fontSize: "10px",
                  borderRadius: "6px",
                  border: customBg === b.bg && currentTheme === "custom" ? "1px solid var(--accent)" : "1px solid var(--line)",
                  background: b.bg,
                  color: "#fff",
                  cursor: "pointer",
                }}
              >
                {b.label}
              </button>
            ))}
          </div>

          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", borderTop: "1px solid var(--line)", paddingTop: 10 }}>
            <span style={{ fontSize: "10px", color: "var(--muted)" }}>Active: {currentTheme.toUpperCase()}</span>
            <button
              type="button"
              onClick={resetTheme}
              style={{
                border: 0,
                background: "transparent",
                color: "var(--accent)",
                fontSize: "11px",
                fontWeight: 700,
                cursor: "pointer",
              }}
            >
              Reset to Default
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
