import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#ffffff",
        surface: "#ffffff",
        muted: "#f9fafb",
        border: "#e5e7eb",
        ink: "#111827",
        subtle: "#6b7280",
        accent: "#6366f1",
        accent2: "#06b6d4",
        success: "#16a34a",
        danger: "#dc2626",
        warn: "#f59e0b",
      },
      boxShadow: {
        card: "0 1px 2px rgba(15,23,42,0.05), 0 1px 3px rgba(15,23,42,0.06)",
      },
    },
  },
  plugins: [],
};
export default config;
