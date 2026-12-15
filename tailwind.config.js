/**
 * Konfigurasi Tailwind NALAR.
 * Semua warna, spasi, radius, dan ukuran huruf merujuk ke CSS variables di assets/app.css
 * (lihat DESIGN.md). Jangan menulis hex langsung di template.
 */
const v = (name) => `var(--${name})`;

module.exports = {
  content: ['./templates/**/*.html', './public/static/js/**/*.js'],
  // Kelas yang namanya disusun dinamis di template (mis. verdict-{{ tampil }})
  safelist: [{ pattern: /^(verdict|status|notice|tag)-(layak|tolak|cek|info|data|aturan|sistem)$/ }, 'text-layak', 'text-tolak', 'text-cek'],
  theme: {
    colors: {
      transparent: 'transparent',
      current: 'currentColor',
      white: '#FFFFFF',
      primary: { DEFAULT: v('color-primary'), hover: v('color-primary-hover'), soft: v('color-primary-soft') },
      ink: { DEFAULT: v('color-ink'), 2: v('color-ink-2') },
      muted: v('color-muted'),
      canvas: v('color-canvas'),
      surface: { DEFAULT: v('color-surface'), 2: v('color-surface-2') },
      line: { DEFAULT: v('color-line'), strong: v('color-line-strong') },
      focus: v('color-focus'),
      layak: { DEFAULT: v('color-layak'), soft: v('color-layak-soft'), line: v('color-layak-line') },
      tolak: { DEFAULT: v('color-tolak'), soft: v('color-tolak-soft'), line: v('color-tolak-line') },
      cek: { DEFAULT: v('color-cek'), soft: v('color-cek-soft'), line: v('color-cek-line') },
    },
    fontFamily: {
      sans: ['"Atkinson Hyperlegible Next"', 'system-ui', '-apple-system', '"Segoe UI"', 'Roboto', 'sans-serif'],
      mono: ['"Atkinson Hyperlegible Mono"', 'ui-monospace', 'Menlo', 'Consolas', 'monospace'],
    },
    fontSize: {
      xs: ['var(--text-xs)', { lineHeight: '1rem' }],
      sm: ['var(--text-sm)', { lineHeight: '1.25rem' }],
      base: ['var(--text-base)', { lineHeight: '1.5rem' }],
      lg: ['var(--text-lg)', { lineHeight: '1.75rem' }],
      xl: ['var(--text-xl)', { lineHeight: '1.75rem' }],
      '2xl': ['var(--text-2xl)', { lineHeight: '2rem' }],
      '3xl': ['var(--text-3xl)', { lineHeight: '2.375rem' }],
      '4xl': ['var(--text-4xl)', { lineHeight: '2.75rem' }],
    },
    borderRadius: {
      none: '0',
      sm: v('radius-sm'),
      DEFAULT: v('radius-sm'),
      md: v('radius-md'),
      full: '9999px',
    },
    extend: {
      maxWidth: { content: '72rem', prose: '42rem' },
      boxShadow: { float: '0 1px 2px rgb(15 23 42 / 0.08), 0 4px 12px rgb(15 23 42 / 0.06)' },
      minHeight: { tap: '44px' },
      minWidth: { tap: '44px' },
      height: { tap: '44px' },
    },
  },
  plugins: [],
};
