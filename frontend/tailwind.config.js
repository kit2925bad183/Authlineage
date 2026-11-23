/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      colors: {
        brand: {
          bg: "#F6F8FC",
          surface: "#FFFFFF",
          "surface-subtle": "#F0F4FA",
          primary: "#315EF6",
          "primary-dark": "#2448C7",
          "primary-light": "#EEF2FF",
          secondary: "#6557D9",
          success: "#159B72",
          warning: "#D99525",
          critical: "#DC4B55",
          text: "#182338",
          "text-muted": "#69778D",
          border: "#E5EAF2",
          "border-focus": "#B4C6FC",
        },
        navy: {
          50: "#f0f4f8",
          100: "#d9e2ec",
          200: "#bcccdc",
          300: "#9fb3c8",
          400: "#829ab1",
          500: "#627d98",
          600: "#486581",
          700: "#334e68",
          800: "#243b53",
          900: "#102a43",
          950: "#0b1d30",
        },
        cyber: {
          blue: "#315EF6",
          green: "#159B72",
          orange: "#D99525",
          red: "#DC4B55",
          slate: "#182338",
        },
      },
      fontFamily: {
        sans: ["Inter", "-apple-system", "BlinkMacSystemFont", "Segoe UI", "sans-serif"],
        mono: ["JetBrains Mono", "Fira Code", "Consolas", "monospace"],
      },
      boxShadow: {
        xs: "0 1px 2px 0 rgba(16, 24, 40, 0.05)",
        card: "0 1px 3px 0 rgba(16, 24, 40, 0.08), 0 1px 2px -1px rgba(16, 24, 40, 0.06)",
        dropdown: "0 4px 12px -2px rgba(16, 24, 40, 0.12), 0 2px 4px -2px rgba(16, 24, 40, 0.08)",
        modal: "0 20px 25px -5px rgba(16, 24, 40, 0.15), 0 8px 10px -6px rgba(16, 24, 40, 0.1)",
      },
    },
  },
  plugins: [],
};
