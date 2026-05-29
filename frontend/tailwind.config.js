/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bgdark: "#0b1020",
        panel: "#121833",
        accent: "#14b8a6",
      },
      keyframes: {
        pulseDot: {
          "0%,100%": { opacity: 1 },
          "50%": { opacity: 0.3 },
        },
      },
      animation: {
        pulseDot: "pulseDot 1s ease-in-out infinite",
      },
    },
  },
  plugins: [],
};
