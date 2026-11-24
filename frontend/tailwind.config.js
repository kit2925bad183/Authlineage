/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        // AuthLineage Design Tokens
        brand: {
          navy: "#17243B",
          primary: "#315EF6",
          "primary-dark": "#2448C7",
          "primary-light": "#E7EEFF",
          indigo: "#6856D9",
          teal: "#20B49A",
          mint: "#DDF5EC",
          "soft-blue": "#E7EEFF",
          "soft-purple": "#EEE9FF",
          "soft-orange": "#FFF0DF",
          "soft-red": "#FFE7E8",
          bg: "#F3F6FA",
          surface: "#FFFFFF",
          "surface-subtle": "#F8FAFC",
          border: "#E5EAF1",
          text: "#182338",
          "text-muted": "#718096",
          // Status tokens
          regression: "#EF4444",
          risk: "#F59E0B",
          intended: "#10B981",
          uncertain: "#EAB308",
          insufficient: "#94A3B8",
          success: "#20B49A",
        },
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "Roboto", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "Consolas", "monospace"],
      },
      boxShadow: {
        xs: "0 1px 2px 0 rgba(23, 36, 59, 0.04)",
        card: "0 2px 8px -2px rgba(23, 36, 59, 0.05), 0 1px 3px 0 rgba(23, 36, 59, 0.03)",
        "card-hover": "0 12px 24px -6px rgba(23, 36, 59, 0.08), 0 4px 8px -2px rgba(23, 36, 59, 0.04)",
        "3d": "0 6px 16px -4px rgba(49, 94, 246, 0.18), 0 2px 6px -1px rgba(23, 36, 59, 0.08)",
        dropdown: "0 8px 24px -4px rgba(23, 36, 59, 0.12), 0 2px 6px -2px rgba(23, 36, 59, 0.06)",
        modal: "0 24px 38px -6px rgba(23, 36, 59, 0.18), 0 8px 12px -4px rgba(23, 36, 59, 0.08)",
        glow: "0 0 20px -3px rgba(49, 94, 246, 0.35)",
        "glow-teal": "0 0 20px -3px rgba(32, 180, 154, 0.35)",
        "glow-red": "0 0 20px -3px rgba(239, 68, 68, 0.35)",
      },
      borderRadius: {
        xl: "14px",
        "2xl": "18px",
        "3xl": "24px",
      },
    },
  },
  plugins: [],
};
