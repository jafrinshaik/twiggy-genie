/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["DM Sans", "sans-serif"],
        display: ["Space Grotesk", "sans-serif"],
      },
      colors: {
        ink: "#101010",
        panel: "#191919",
        muted: "#9b9b9b",
        lime: "#c7f36b",
        orange: "#ff8a3d",
      },
      boxShadow: {
        glow: "0 0 35px rgba(199,243,107,.18)",
      },
    },
  },
  plugins: [],
};
