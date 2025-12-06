/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx,ts,tsx}"],
  theme: {
    extend: {
      backgroundImage: { 'background':"url('/images/background.jpg')"},
    },
  },
  plugins: [],
}; 

