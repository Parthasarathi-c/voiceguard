/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        ink: {
          950: '#080d16',
          900: '#0b1220',
          800: '#111b2e',
          700: '#18253d',
        },
        brand: {
          50: '#eefbf7',
          100: '#d5f5ec',
          200: '#aeead9',
          300: '#79d8c1',
          400: '#43bfa5',
          500: '#20a389',
          600: '#15836f',
          700: '#14695b',
          800: '#14544a',
          900: '#13463e',
        },
      },
      fontFamily: {
        sans: [
          'Inter',
          'ui-sans-serif',
          'system-ui',
          '-apple-system',
          'Segoe UI',
          'Roboto',
          'Helvetica Neue',
          'Arial',
          'sans-serif',
        ],
        mono: ['ui-monospace', 'SFMono-Regular', 'Menlo', 'monospace'],
      },
      boxShadow: {
        card: '0 1px 2px rgba(8, 13, 22, 0.06), 0 8px 24px rgba(8, 13, 22, 0.06)',
      },
    },
  },
  plugins: [],
}
