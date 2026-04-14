import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./app/**/*.{js,ts,jsx,tsx}', './public/**/*.svg'],
  theme: {
    extend: {
      colors: {
        'vs-primary': '#042C53',
        'vs-accent': '#378ADD',
        'vs-highlight': '#85B7EB',
        'vs-surface': '#0C447C',
        'vs-surface-2': '#185FA5',
        'vs-profit': '#1D9E75',
        'vs-loss': '#A32D2D',
        'vs-neutral': '#444441',
        'vs-text-primary': '#E6F1FB',
        'vs-text-secondary': '#85B7EB',
        'vs-text-muted': '#378ADD',
      },
      fontFamily: {
        sans: ['var(--font-vs-sans)', 'Inter', 'Segoe UI', 'sans-serif'],
        mono: [
          'var(--font-vs-mono)',
          'JetBrains Mono',
          'Fira Code',
          'Consolas',
          'monospace',
        ],
      },
      boxShadow: {
        card: '0 24px 60px rgba(2, 9, 18, 0.42)',
      },
    },
  },
  plugins: [],
};

export default config;
