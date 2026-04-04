/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        fruit: {
          green: '#4ade80',
          yellow: '#facc15',
          orange: '#fb923c',
          red: '#f87171',
          brown: '#78350f'
        },
        agri: {
          darkGreen: '#2E7D32',
          lightYellow: '#FFF59D',
          orangeAccent: '#FF7043',
          softGreen: '#E8F5E9',
          skyBlue: '#E1F5FE'
        }
      },
      fontFamily: {
        poppins: ['Poppins', 'sans-serif'],
        hindi: ['Noto Sans Devanagari', 'sans-serif'],
        telugu: ['Noto Sans Telugu', 'sans-serif'],
      }
    },
  },
  plugins: [],
}
