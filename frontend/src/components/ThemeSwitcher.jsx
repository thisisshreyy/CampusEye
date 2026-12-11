import React, { useState, useEffect, useLayoutEffect, useRef } from "react";
import { createPortal } from "react-dom";

export const DEFAULT_THEME_ID = "amber";

export const PRESET_THEMES = [
  { id: "amber", name: "Amber (Default)", icon: "🟠", accent: "#f28a24", bg: "#141414", surface: "#1b1b1b", isDark: true },
  { id: "black", name: "Black (Midnight)", icon: "⚫", accent: "#ffffff", bg: "#09090b", surface: "#121215", isDark: true },
  { id: "white", name: "White (Clean Light)", icon: "⚪", accent: "#2563eb", bg: "#f8fafc", surface: "#ffffff", isDark: false },
  { id: "blue", name: "Oceanic Blue", icon: "🔵", accent: "#3b82f6", bg: "#070d19", surface: "#0b1528", isDark: true },
  { id: "emerald", name: "Emerald Forest", icon: "🟢", accent: "#10b981", bg: "#04120b", surface: "#091e14", isDark: true },
  { id: "purple", name: "Cyber Violet", icon: "🟣", accent: "#a855f7", bg: "#0e0919", surface: "#160e26", isDark: true },
];

export const ACCENT_SWATCHES = [
  "#2563eb", // Royal Blue
  "#f28a24", // Sunset Amber
  "#10b981", // Emerald Green
  "#a855f7", // Violet
  "#ef4444", // Crimson Red
  "#06b6d4", // Electric Cyan
  "#ec4899", // Rose Pink
  "#eab308", // Golden Yellow
  "#ffffff", // Crisp White
  "#0f172a", // Deep Slate
];

function isColorDark(hex) {
  if (!hex || typeof hex !== "string" || !hex.startsWith("#")) return true;
  const c = hex.replace("#", "");
  const fullHex = c.length === 3 ? c.split("").map(ch => ch + ch).join("") : c;
  const r = parseInt(fullHex.substring(0, 2), 16) || 0;
  const g = parseInt(fullHex.substring(2, 4), 16) || 0;
  const b = parseInt(fullHex.substring(4, 6), 16) || 0;
  const luminance = (0.299 * r + 0.587 * g + 0.114 * b) / 255;
  return luminance < 0.5;
}

function getSavedThemeId() {
  if (localStorage.getItem("campuseye_theme_explicit") === "1") {
    return localStorage.getItem("campuseye_theme_id") || DEFAULT_THEME_ID;
  }
  return DEFAULT_THEME_ID;
}

export function applyTheme(themeId, customAccent = null, customBg = null, persist = true) {
  const root = document.documentElement;
  root.setAttribute("data-theme", themeId);
  if (persist) {
    localStorage.setItem("campuseye_theme_id", themeId);
    localStorage.setItem("campuseye_theme_explicit", "1");
  }

  if (themeId === "custom" && customAccent) {
    const isDark = customBg ? isColorDark(customBg) : true;
    root.style.setProperty("--accent", customAccent);
    root.style.setProperty("--accent-bright", customAccent);
    root.style.setProperty("--accent-soft", `${customAccent}26`);
    if (persist) {
      localStorage.setItem("campuseye_custom_accent", customAccent);
    }

    if (customBg) {
      root.style.setProperty("--bg", customBg);
      if (persist) {
        localStorage.setItem("campuseye_custom_bg", customBg);
      }
      if (!isDark) {
        // Light custom mode
        root.style.setProperty("--surface", "#ffffff");
        root.style.setProperty("--surface-2", "#f1f5f9");
        root.style.setProperty("--surface-3", "#e2e8f0");
        root.style.setProperty("--line", "#e2e8f0");
        root.style.setProperty("--line-strong", "#cbd5e1");
        root.style.setProperty("--muted", "#64748b");
        root.style.setProperty("--text", "#1e293b");
        root.style.setProperty("--strong", "#0f172a");
        root.style.setProperty("--shadow", "0 10px 30px rgba(0,0,0,0.08)");
      } else {
        // Dark custom mode
        root.style.setProperty("--surface", "#121215");
        root.style.setProperty("--surface-2", "#18181c");
        root.style.setProperty("--surface-3", "#222227");
        root.style.setProperty("--line", "#27272a");
        root.style.setProperty("--line-strong", "#3f3f46");
        root.style.setProperty("--muted", "#a1a1aa");
        root.style.setProperty("--text", "#f4f4f5");
        root.style.setProperty("--strong", "#ffffff");
        root.style.setProperty("--shadow", "0 14px 40px rgba(0,0,0,.55)");
      }
    }
  } else {
    // Clear all inline overrides so preset data-theme CSS takes over cleanly
    [
      "--accent", "--accent-bright", "--accent-soft",
      "--bg", "--surface", "--surface-2", "--surface-3",
      "--line", "--line-strong", "--muted", "--text", "--strong", "--shadow"
    ].forEach((prop) => root.style.removeProperty(prop));
  }
}

export function initSavedTheme() {
  const savedTheme = getSavedThemeId();
  const savedAccent = localStorage.getItem("campuseye_custom_accent");
  const savedBg = localStorage.getItem("campuseye_custom_bg");
  applyTheme(savedTheme, savedAccent, savedBg, false);
}

export default function ThemeSwitcher({ className = "" }) {
  const [currentTheme, setCurrentTheme] = useState(() => getSavedThemeId());
  const [customColor, setCustomColor] = useState(() => localStorage.getItem("campuseye_custom_accent") || "#2563eb");
  const [customBg, setCustomBg] = useState(() => localStorage.getItem("campuseye_custom_bg") || "#09090b");
  const [open, setOpen] = useState(false);
  const [popupPos, setPopupPos] = useState({ top: 64, left: 16 });
  const menuRef = useRef(null);
  const modalRef = useRef(null);

  useEffect(() => {
    initSavedTheme();
  }, []);

  useLayoutEffect(() => {
    if (!open) return;
    const updatePosition = () => {
      if (!menuRef.current) return;
      const rect = menuRef.current.getBoundingClientRect();
      const modalWidth = Math.min(320, window.innerWidth - 24);
      const left = Math.max(12, Math.min(rect.right - modalWidth, window.innerWidth - modalWidth - 12));
      const top = Math.min(rect.bottom + 8, Math.max(12, window.innerHeight - 120));
      setPopupPos({ top, left, width: modalWidth });
    };
    updatePosition();
    window.addEventListener("resize", updatePosition);
    window.addEventListener("scroll", updatePosition, true);
    return () => {
      window.removeEventListener("resize", updatePosition);
      window.removeEventListener("scroll", updatePosition, true);
    };
  }, [open]);

  useEffect(() => {
    const handleOutsideClick = (e) => {
      const inTrigger = menuRef.current && menuRef.current.contains(e.target);
      const inModal = modalRef.current && modalRef.current.contains(e.target);
      if (!inTrigger && !inModal) {
        setOpen(false);
      }
    };
    const handleKeyDown = (e) => {
      if (e.key === "Escape") setOpen(false);
    };
    if (open) {
      document.addEventListener("mousedown", handleOutsideClick);
      document.addEventListener("keydown", handleKeyDown);
    }
    return () => {
      document.removeEventListener("mousedown", handleOutsideClick);
      document.removeEventListener("keydown", handleKeyDown);
    };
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
    setCurrentTheme(DEFAULT_THEME_ID);
    applyTheme(DEFAULT_THEME_ID);
    setOpen(false);
  };

  return (
    <div className={`theme-switcher-wrapper ${className}`} ref={menuRef} style={{ position: "relative" }}>
      <div className="theme-nav-bar" title="Change CampusEye color theme">
        {/* Preset Black Button */}
        <button
          type="button"
          className={`theme-pill-btn ${currentTheme === "black" ? "active" : ""}`}
          onClick={() => selectPreset("black")}
          title="Switch to Midnight Black theme"
        >
          <span>⚫</span> Black
        </button>

        {/* Preset White Button */}
        <button
          type="button"
          className={`theme-pill-btn ${currentTheme === "white" ? "active" : ""}`}
          onClick={() => selectPreset("white")}
          title="Switch to Clean White theme"
        >
          <span>⚪</span> White
        </button>

        {/* Color Palette Button */}
        <button
          type="button"
          className={`theme-pill-btn ${open || !["black", "white"].includes(currentTheme) ? "active" : ""}`}
          onClick={() => setOpen(!open)}
          title="Open Color Palette & Themes"
        >
          <span>🎨</span> Palette {open ? "▲" : "▼"}
        </button>
      </div>

      {open && createPortal(
        <div
          ref={modalRef}
          className="theme-palette-modal"
          style={{
            position: "fixed",
            top: `${popupPos.top}px`,
            left: `${popupPos.left}px`,
            right: "auto",
            marginTop: 0,
            width: `${popupPos.width || 320}px`,
            maxHeight: `calc(100vh - ${Math.max(12, popupPos.top) + 12}px)`,
            overflowY: "auto",
            zIndex: 9999,
          }}
        >
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
            <strong style={{ fontSize: "13px", color: "var(--strong)" }}>🎨 Choose Theme &amp; Colors</strong>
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
                  border: currentTheme === theme.id ? `2px solid var(--accent)` : "1px solid var(--line)",
                  background: currentTheme === theme.id ? "var(--accent-soft)" : "var(--surface-2)",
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
                    border: "1px solid var(--line-strong)",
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
                style={{
                  backgroundColor: hex,
                  color: isColorDark(hex) ? "#ffffff" : "#0f172a",
                  border: currentTheme === "custom" && customColor.toLowerCase() === hex.toLowerCase()
                    ? "2px solid var(--accent)"
                    : "1px solid var(--line-strong)",
                }}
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
          <div style={{ display: "grid", gridTemplateColumns: "repeat(3, 1fr)", gap: "6px", marginBottom: 14 }}>
            {[
              { label: "White", bg: "#ffffff", dark: false },
              { label: "Off-White", bg: "#f8fafc", dark: false },
              { label: "Midnight", bg: "#09090b", dark: true },
              { label: "Pure Black", bg: "#000000", dark: true },
              { label: "Deep Navy", bg: "#070d19", dark: true },
              { label: "Charcoal", bg: "#141414", dark: true },
            ].map((b) => (
              <button
                key={b.bg}
                type="button"
                onClick={() => selectCustomBg(b.bg)}
                style={{
                  padding: "6px 4px",
                  fontSize: "10px",
                  borderRadius: "6px",
                  border: customBg === b.bg && currentTheme === "custom" ? "2px solid var(--accent)" : "1px solid var(--line)",
                  background: b.bg,
                  color: b.dark ? "#ffffff" : "#0f172a",
                  cursor: "pointer",
                  fontWeight: customBg === b.bg && currentTheme === "custom" ? 700 : 500,
                  boxShadow: "0 1px 3px rgba(0,0,0,0.1)",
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
              Reset to Default (Amber)
            </button>
          </div>
        </div>,
        document.body
      )}
    </div>
  );
}
