import React from "react";
import { Moon, Sun } from "lucide-react";
import type { ThemeMode } from "../hooks/useTheme";

interface ThemeToggleProps {
  theme: ThemeMode;
  onToggle: () => void;
}

export const ThemeToggle: React.FC<ThemeToggleProps> = ({ theme, onToggle }) => {
  const isLight = theme === "light";

  return (
    <button
      type="button"
      className={`theme-toggle ${isLight ? "is-light" : "is-dark"}`}
      onClick={onToggle}
      aria-label={isLight ? "Switch to Dark Neumorphism theme" : "Switch to Light Glassmorphism theme"}
      aria-pressed={isLight}
      title={isLight ? "Switch to Dark Mode (Neumorphism)" : "Switch to Light Mode (Glassmorphism)"}
    >
      <span className="theme-toggle-track" aria-hidden="true">
        <span className="theme-toggle-icon-slot sun-slot">
          <Sun size={12} />
        </span>
        <span className="theme-toggle-icon-slot moon-slot">
          <Moon size={12} />
        </span>
        <span className="theme-toggle-thumb">
          {isLight ? <Sun size={13} /> : <Moon size={13} />}
        </span>
      </span>
      <span className="theme-toggle-label">
        {isLight ? "Light Glass" : "Dark Neu"}
      </span>
    </button>
  );
};
