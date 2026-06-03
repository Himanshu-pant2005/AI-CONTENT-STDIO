/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,jsx,ts,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        obsidian: "#0a0a0f",
        charcoal: "#13131a",
        slate: "#1e1e2e",
        gold: "#c9a84c",
        "gold-light": "#e8c97e",
        ember: "#e85d26",
      },
      fontFamily: {
        cinzel: ["Cinzel", "serif"],
      }
    },
  },
  plugins: [],
}