import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        // StoryHack Premium Palette — Amber/Stone, no purple/blue AI clichés
        brand: {
          50:  "#FFF8F1",
          100: "#FEECDC",
          200: "#FCD9BD",
          300: "#FDBA8C",
          400: "#FF8A4C",
          500: "#FF5A1F",
          600: "#D03801",
          700: "#B43403",
          800: "#8A2C0D",
          900: "#771D1D",
        },
        surface: {
          DEFAULT: "#F9F8F6",
          card:    "#FFFFFF",
          hover:   "#F3F2EF",
          border:  "#E8E6E1",
          input:   "#FAFAF8",
        },
        ink: {
          DEFAULT: "#1C1917",
          secondary: "#57534E",
          muted: "#A8A29E",
          faint: "#D6D3D1",
        },
        status: {
          ready:  "#16A34A",
          draft:  "#D97706",
          error:  "#DC2626",
          active: "#16A34A",
          idle:   "#A8A29E",
        },
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
      },
      boxShadow: {
        card:  "0 1px 3px rgba(0,0,0,0.06), 0 1px 2px rgba(0,0,0,0.04)",
        modal: "0 20px 60px rgba(0,0,0,0.15), 0 8px 24px rgba(0,0,0,0.10)",
        top:   "0 1px 0 rgba(0,0,0,0.06)",
      },
      borderRadius: {
        xl2: "1rem",
        xl3: "1.25rem",
      },
    },
  },
  plugins: [],
};

export default config;
