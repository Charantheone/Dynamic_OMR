/** @type {import('tailwindcss').Config} */
module.exports = {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: { 50: "#eef6ff", 600: "#1f5eff", 700: "#1849c7", 900: "#102a56" }
      }
    }
  },
  plugins: []
};
