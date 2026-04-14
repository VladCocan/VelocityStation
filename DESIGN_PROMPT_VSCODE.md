# VelocityStation — Design System Prompt for VS Code + GitHub Copilot

## Context
You are building **VelocityStation**, an EVE Online trading application.
Use this prompt as a reference when generating components, styles, or UI code.

---

## Brand Identity

**App name:** VelocityStation  
**Tagline:** Trade at Warp Speed  
**Theme:** Sci-fi / Space trading terminal — dark, precise, fast

---

## Color Palette

Use these exact values. Define them as CSS variables in `:root` and as a Tailwind config if applicable.

```css
:root {
  /* Brand */
  --vs-primary:     #042C53;  /* Deep space navy — main background */
  --vs-accent:      #378ADD;  /* Warp blue — interactive elements, borders */
  --vs-highlight:   #85B7EB;  /* Starlight — secondary text, icons */
  --vs-surface:     #0C447C;  /* Card/panel background */
  --vs-surface-2:   #185FA5;  /* Elevated surfaces */

  /* Semantic */
  --vs-profit:      #1D9E75;  /* Green — positive values, gains */
  --vs-loss:        #A32D2D;  /* Red — negative values, losses */
  --vs-neutral:     #444441;  /* Gray — neutral data */

  /* Text */
  --vs-text-primary:   #E6F1FB;
  --vs-text-secondary: #85B7EB;
  --vs-text-muted:     #378ADD;

  /* Borders */
  --vs-border:      rgba(55, 138, 221, 0.25);
  --vs-border-strong: rgba(55, 138, 221, 0.5);
}
```

---

## Typography

```css
/* Headings & UI labels */
font-family: 'Inter', 'Segoe UI', sans-serif;
font-weight: 500;

/* Prices, ISK values, numerical data */
font-family: 'JetBrains Mono', 'Fira Code', 'Consolas', monospace;

/* Body text */
font-weight: 400;
line-height: 1.6;
```

**Rules:**
- All prices/ISK values → monospace font
- Positive delta → `var(--vs-profit)` + prefix `+`
- Negative delta → `var(--vs-loss)` + prefix `-`
- Large numbers → formatted with `.toLocaleString()` or `Intl.NumberFormat`

---

## Logo & Icon Usage

Assets are in `velocitystation-brand/`:
- `logo-primary.svg` — full logo, dark background
- `logo-light-bg.svg` — full logo, light background
- `logo-transparent.svg` — full logo, transparent bg
- `favicon-32.svg`, `favicon-16.svg` — browser favicons
- `app-icon-512.svg` — app icon / PWA icon
- `icon-mono-light.svg`, `icon-mono-dark.svg` — monochrome variants

```html
<!-- In <head> -->
<link rel="icon" type="image/svg+xml" href="/brand/favicon-32.svg" sizes="32x32"/>
<link rel="icon" type="image/svg+xml" href="/brand/favicon-16.svg" sizes="16x16"/>
```

---

## Component Guidelines

### Navbar
```
Background: var(--vs-primary)
Border-bottom: 1px solid var(--vs-border)
Logo: left-aligned, use logo-transparent.svg
Nav items: var(--vs-text-secondary), hover → var(--vs-text-primary)
Active item: var(--vs-accent) underline
ISK balance badge: background var(--vs-profit), monospace font
```

### Cards / Panels
```
Background: var(--vs-surface)
Border: 1px solid var(--vs-border)
Border-radius: 8px
Padding: 16px 20px
Header border-bottom: 1px solid var(--vs-border)
```

### Data Tables (Order Book, Market)
```
Background: var(--vs-primary)
Row hover: var(--vs-surface) background
Buy orders: var(--vs-profit) colored
Sell orders: var(--vs-loss) colored
Column headers: var(--vs-text-muted), uppercase, letter-spacing: 0.05em
All price columns: monospace font
```

### Buttons
```
Primary:   bg var(--vs-accent),       text var(--vs-primary),    border none
Secondary: bg transparent,            text var(--vs-accent),     border 1px solid var(--vs-accent)
Danger:    bg var(--vs-loss),         text #FCEBEB,              border none
Success:   bg var(--vs-profit),       text #E1F5EE,              border none
Border-radius: 6px
Padding: 8px 16px
Font-weight: 500
```

### Price / Delta Badge
```jsx
// Example React component pattern
const Delta = ({ value }) => (
  <span style={{
    color: value >= 0 ? 'var(--vs-profit)' : 'var(--vs-loss)',
    fontFamily: 'monospace'
  }}>
    {value >= 0 ? '+' : ''}{value.toFixed(2)}%
  </span>
)
```

---

## EVE Online Specific

- **ISK** = in-game currency, always format: `1,420,000,000 ISK` or `1.42B ISK`
- **Regions/Systems** displayed in `var(--vs-text-secondary)`
- **Item names** in `var(--vs-text-primary)`, bold
- **Station names** truncated with ellipsis if too long
- **Volume** always with `.toLocaleString()` formatting

---

## Tailwind Config (if using Tailwind)

```js
// tailwind.config.js
module.exports = {
  theme: {
    extend: {
      colors: {
        'vs-primary':   '#042C53',
        'vs-accent':    '#378ADD',
        'vs-highlight': '#85B7EB',
        'vs-surface':   '#0C447C',
        'vs-profit':    '#1D9E75',
        'vs-loss':      '#A32D2D',
        'vs-neutral':   '#444441',
      },
      fontFamily: {
        sans:  ['Inter', 'Segoe UI', 'sans-serif'],
        mono:  ['JetBrains Mono', 'Fira Code', 'Consolas', 'monospace'],
      }
    }
  }
}
```



*VelocityStation Brand System v1.0 — generated for VS Code + GitHub Copilot integration*
