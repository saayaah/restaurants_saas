/** @type {import('tailwindcss').Config} */
// One brand palette (from the client's design brief). Existing "slate" classes map onto it, so every screen follows it.
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        brand: {
          forest: "#287653",
          dark: "#205E43",
          soft: "#E8F2EC",
        },
        slate: {
          50: "#F5F6F5",
          100: "#F5F6F5",
          200: "#E8EBE9",
          300: "#E8EBE9",
          400: "#858B87",
          500: "#858B87",
          600: "#5C6360",
          700: "#3F4644",
          800: "#252B29",
          900: "#252B29",
        },
      },
      fontFamily: {
        sans: ["Manrope", "system-ui", "Segoe UI", "Arial", "sans-serif"],
      },
      borderRadius: {
        card: "12px",
        control: "10px",
      },
    },
  },
  plugins: [],
};
