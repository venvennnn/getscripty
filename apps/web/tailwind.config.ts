import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#1E2D3D",
        muted: "#435160",
        subtle: "#566472",
        lake: "#4A7BA6",
        chip: "#E2EAF0",
        "chip-text": "#2E4A63",
        critical: "#B4532A",
        "critical-bg": "#F3E2D8",
        "critical-text": "#8E3A1A",
        warning: "#C9962B",
        "warning-bg": "#F2EAD0",
        "warning-text": "#6B5112",
        pass: "#4F8A68",
        "pass-bg": "#E0ECE2",
        "pass-text": "#2F5E43",
        line: "#D9E0E5",
        "code-bg": "#F1F3F2",
        cream: "#FAF8F3",
      },
      fontFamily: {
        display: ["var(--font-display)", "Georgia", "serif"],
        sans: ["var(--font-sans)", "sans-serif"],
        mono: ["var(--font-mono)", "ui-monospace", "monospace"],
      },
      boxShadow: {
        panel: "0 12px 32px rgba(30, 40, 60, 0.10)",
      },
    },
  },
  plugins: [],
};

export default config;
