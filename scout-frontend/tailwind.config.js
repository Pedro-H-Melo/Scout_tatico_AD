/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  darkMode: 'class',
  theme: {
    extend: {
      colors: {
        bg: { DEFAULT: '#050A14', 2: '#0A1520', 3: '#071020' },
        border: { DEFAULT: '#1E3040', light: '#2A3F52' },
        red: { brand: '#FF6B6B', glow: '#FF3B5C' },
        green: { brand: '#00E676', dark: '#00C853' },
        gold: '#FFB800',
        blue: { neon: '#40C4FF' },
        purple: { brand: '#7C4DFF' },
      },
      fontFamily: {
        display: ['"Inter"', 'sans-serif'],
      },
      animation: {
        'fade-in': 'fadeIn 0.3s ease-out',
        'slide-up': 'slideUp 0.4s ease-out',
        'pulse-soft': 'pulseSoft 2s infinite',
      },
      keyframes: {
        fadeIn: {
          '0%': { opacity: '0' },
          '100%': { opacity: '1' },
        },
        slideUp: {
          '0%': { opacity: '0', transform: 'translateY(10px)' },
          '100%': { opacity: '1', transform: 'translateY(0)' },
        },
        pulseSoft: {
          '0%, 100%': { opacity: '1' },
          '50%': { opacity: '0.5' },
        },
      },
    },
  },
  plugins: [],
}
