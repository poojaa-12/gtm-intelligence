/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#08111f",
        card: "#10192b",
        line: "#24344d",
        muted: "#93a4c3",
        good: "#3dd68c",
        bad: "#ff7b7b",
        accent: "#8eb6ff",
      },
      fontFamily: {
        sans: ["IBM Plex Sans", "ui-sans-serif", "system-ui", "sans-serif"],
      },
    },
  },
  plugins: [],
};
