/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        navy: { 950: "#070b18", 900: "#0b1020", 800: "#121a33", 700: "#1b2547", 600: "#2a3563" },
        brand: { blue: "#3b82f6", violet: "#8b5cf6" },
      },
      fontFamily: { sans: ["Inter", "ui-sans-serif", "system-ui", "sans-serif"] },
      keyframes: { fadeUp: { "0%": { opacity: 0, transform: "translateY(12px)" }, "100%": { opacity: 1, transform: "none" } } },
      animation: { "fade-up": "fadeUp .45s ease-out both" },
    },
  },
  plugins: [],
};
