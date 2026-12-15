// Menyusun sprite SVG dari ikon Lucide yang benar-benar dipakai NALAR.
// Jalankan: npm run build:icons  (keluaran: templates/partials/icons.svg.html)
import { readFileSync, writeFileSync } from 'node:fs';

const ICONS = [
  'circle-check', 'circle-x', 'triangle-alert', 'circle-dashed', 'circle-help', 'info',
  'database', 'scale', 'cpu', 'search', 'printer', 'download', 'upload', 'link', 'copy',
  'file-text', 'file-spreadsheet', 'user', 'users', 'log-out', 'log-in', 'menu', 'x',
  'chevron-down', 'chevron-right', 'arrow-left', 'arrow-up-down', 'arrow-up', 'arrow-down',
  'map-pin', 'phone', 'clock', 'sliders-horizontal', 'shield-check', 'history', 'plus',
  'house', 'zap', 'briefcase', 'wallet', 'check', 'list-checks', 'external-link', 'filter',
  'refresh-cw', 'id-card', 'calendar', 'eye'
];

const parts = ICONS.map((name) => {
  const raw = readFileSync(new URL(`../node_modules/lucide-static/icons/${name}.svg`, import.meta.url), 'utf8');
  const inner = raw.replace(/<!--[\s\S]*?-->/g, '').replace(/^[\s\S]*?<svg[^>]*>/, '').replace(/<\/svg>\s*$/, '').replace(/\s+/g, ' ').trim();
  return `<symbol id="i-${name}" viewBox="0 0 24 24">${inner}</symbol>`;
});

const out = `{# Dibuat otomatis oleh tools/build-icons.mjs dari lucide-static (ISC). Jangan diedit manual. #}
<svg xmlns="http://www.w3.org/2000/svg" style="display:none" aria-hidden="true" focusable="false">
${parts.join('\n')}
</svg>
`;
writeFileSync(new URL('../templates/partials/icons.svg.html', import.meta.url), out);
console.log(`Sprite ikon: ${ICONS.length} ikon ditulis.`);
