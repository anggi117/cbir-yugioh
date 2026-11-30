---
name: Duel Scanner
description: A lapis-night card scanner with a black-stage landing page and a three-pane console, where cards carry the color and gold marks the chosen item and the one action.
colors:
  void: "#050a18"
  panel: "#080f22"
  card: "#0b1430"
  raise: "#14224a"
  meter-off: "#22305c"
  ring: "rgba(150, 175, 255, 0.13)"
  ring-strong: "rgba(150, 175, 255, 0.24)"
  tx: "#eaf0ff"
  tx2: "#9fb0d8"
  tx3: "#7f93c4"
  gold: "#d9a520"
  gold-hover: "#e6b32e"
  ink-on-gold: "#0a1020"
  info: "#2fb7c9"
  ok: "#46c562"
  bad: "#ff6b5e"
  frame-normal: "#e3b437"
  frame-effect: "#e58a3c"
  frame-ritual: "#4f7fe0"
  frame-fusion: "#9b5de5"
  frame-synchro: "#b8bfcc"
  frame-xyz: "#2c2d36"
  frame-link: "#1a64cf"
  frame-spell: "#1faa8b"
  frame-trap: "#c0398f"
  frame-token: "#9aa0ab"
  frame-skill: "#7a5cff"
  region-jp: "#c23232"
typography:
  hero:
    fontFamily: "Cinzel, 'Palatino Linotype', Georgia, serif"
    fontSize: "clamp(36px, 7vw, 88px)"
    fontWeight: 700
    lineHeight: 1.04
  closing:
    fontFamily: "Cinzel, 'Palatino Linotype', Georgia, serif"
    fontSize: "clamp(32px, 5vw, 64px)"
    fontWeight: 700
    lineHeight: 1.08
  section:
    fontFamily: "Inter, 'Segoe UI', system-ui, -apple-system, sans-serif"
    fontSize: "clamp(30px, 4.6vw, 56px)"
    fontWeight: 600
    lineHeight: 1.07
    letterSpacing: "-0.025em"
  tile-title:
    fontFamily: "Inter, 'Segoe UI', system-ui, -apple-system, sans-serif"
    fontSize: "clamp(24px, 2.4vw, 32px)"
    fontWeight: 600
    lineHeight: 1.13
    letterSpacing: "-0.02em"
  landing-stat:
    fontFamily: "Inter, 'Segoe UI', system-ui, -apple-system, sans-serif"
    fontSize: "clamp(40px, 5vw, 64px)"
    fontWeight: 600
    lineHeight: 1
    letterSpacing: "-0.03em"
  landing-body:
    fontFamily: "Inter, 'Segoe UI', system-ui, -apple-system, sans-serif"
    fontSize: "17px"
    fontWeight: 400
    lineHeight: 1.47
  card-name:
    fontFamily: "Cinzel, 'Palatino Linotype', Georgia, serif"
    fontSize: "clamp(26px, 2.5vw, 36px)"
    fontWeight: 700
    lineHeight: 1.1
    letterSpacing: "0.01em"
  statement:
    fontFamily: "Cinzel, 'Palatino Linotype', Georgia, serif"
    fontSize: "clamp(20px, 2.2vw, 26px)"
    fontWeight: 700
  brand:
    fontFamily: "Cinzel, 'Palatino Linotype', Georgia, serif"
    fontSize: "15px"
    fontWeight: 700
    letterSpacing: "0.06em"
  body:
    fontFamily: "Inter, 'Segoe UI', system-ui, -apple-system, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.5
  body-strong:
    fontFamily: "Inter, 'Segoe UI', system-ui, -apple-system, sans-serif"
    fontSize: "13px"
    fontWeight: 500
  stat:
    fontFamily: "Inter, 'Segoe UI', system-ui, -apple-system, sans-serif"
    fontSize: "22px"
    fontWeight: 500
    fontFeature: "tnum"
  code:
    fontFamily: "'JetBrains Mono', ui-monospace, Consolas, monospace"
    fontSize: "13px"
    fontWeight: 500
rounded:
  xs: "3px"
  sm: "5px"
  md: "8px"
  lg: "10px"
  xl: "20px"
  tile: "28px"
  full: "170px"
spacing:
  xs: "6px"
  sm: "8px"
  md: "12px"
  lg: "16px"
  gutter: "clamp(12px, 2vw, 20px)"
  landing-gap: "24px"
  topbar: "48px"
  touch: "42px"
components:
  topbar:
    backgroundColor: "{colors.void}"
    textColor: "{colors.tx}"
    height: "48px"
    padding: "0 20px"
  pane:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.tx}"
    padding: "16px"
  row:
    backgroundColor: "{colors.card}"
    textColor: "{colors.tx}"
    rounded: "{rounded.md}"
    padding: "8px"
  button:
    backgroundColor: "{colors.card}"
    textColor: "{colors.tx}"
    rounded: "{rounded.sm}"
    padding: "6px 14px"
    height: "42px"
  button-pill:
    backgroundColor: "{colors.gold}"
    textColor: "{colors.ink-on-gold}"
    rounded: "{rounded.full}"
    padding: "0 26px"
    height: "46px"
  button-pill-hover:
    backgroundColor: "{colors.gold-hover}"
  button-pill-nav:
    backgroundColor: "{colors.gold}"
    textColor: "{colors.ink-on-gold}"
    rounded: "{rounded.full}"
    padding: "0 14px"
    height: "34px"
  button-action:
    backgroundColor: "{colors.gold}"
    textColor: "{colors.ink-on-gold}"
    rounded: "{rounded.sm}"
    padding: "0 16px"
    height: "42px"
  segmented-selected:
    backgroundColor: "{colors.raise}"
    textColor: "{colors.tx}"
    rounded: "{rounded.sm}"
    height: "42px"
  chip:
    backgroundColor: "{colors.raise}"
    textColor: "{colors.tx2}"
    rounded: "{rounded.sm}"
    padding: "3px 8px"
  stat-cell:
    backgroundColor: "{colors.card}"
    textColor: "{colors.tx}"
    rounded: "{rounded.md}"
    padding: "10px 12px"
  candidate-tile:
    backgroundColor: "{colors.card}"
    textColor: "{colors.tx2}"
    rounded: "{rounded.sm}"
    padding: "4px"
    width: "84px"
  sleeve:
    backgroundColor: "{colors.card}"
    rounded: "{rounded.md}"
    padding: "6px"
  landing-stage:
    backgroundColor: "{colors.void}"
    rounded: "{rounded.tile}"
  scan-card:
    backgroundColor: "{colors.card}"
    textColor: "{colors.tx}"
    rounded: "{rounded.xl}"
    padding: "22px"
    width: "560px"
  feature-tile:
    backgroundColor: "{colors.card}"
    textColor: "{colors.tx}"
    rounded: "{rounded.tile}"
    padding: "40px 40px 0"
    height: "520px"
  band:
    backgroundColor: "{colors.panel}"
    textColor: "{colors.tx}"
    padding: "120px 0"
  step-card:
    backgroundColor: "{colors.void}"
    textColor: "{colors.tx}"
    rounded: "{rounded.tile}"
    padding: "34px"
    height: "240px"
---

# Design System: Duel Scanner

## Overview

**Creative North Star: "Lapis and Gold"**

A card scanner dressed in deep lapis night with a single thread of gold, the Eye of Wdjat as its mark. It has two faces on one palette. With no photo chosen it is a landing page in the manner of a product launch page: a black stage, one large Cinzel headline, a centered scan card, big rounded feature tiles, a charcoal band with three pipeline steps and stats, and a closing call to action. Once a photo is chosen it becomes a dense three-pane console: input and detected cards on the left, the match in the center, Meta OCG standing on the right.

Both faces recede behind the cards. Card art, frame colors, printed codes and match state carry the chroma; the shell is blue-black tonal steps separated by 1px ring edges, not shadows. One item is chosen at a time and wears gold; the single primary action also wears gold. Copy is short English and meaning is carried by visuals (seal, meter, tiles, boxes on the photo).

**Key Characteristics:**
- Four lapis surface steps (void, panel, card, raise) with inset 1px ring edges.
- Gold marks the selected item and the primary action; the Eye of Wdjat logo is gold line art.
- Inter for UI, Cinzel for headlines, card names and brand, JetBrains Mono for codes and numbers.
- Frame-type colors tag the matched card; ok/info/bad tag match strength.
- Signatures: sleeve gloss sweep on card images, the five-segment confidence meter with shield seal, the scan beam and green detection frame.
- Detected rows and candidate tiles are clickable and drive the selection.

## Colors

A cool lapis-black palette in which saturated hues belong only to cards, match state and one gold.

### Primary
- **Foil Gold** (`gold`): the selected row, tile, segment or version; the pill call to action (Scan a card) and the single action button; the logo; focus ring and text selection. Hover on the pill steps to `gold-hover`. Text on gold is `ink-on-gold`.

### Secondary
- **Scan Green** (`ok`): detection and strong match. Scan grid, beam, brackets, polygon frames, strong seal and meter.
- **Info Teal** (`info`): likely match, meter and seal outline.
- **Alert Coral** (`bad`): weak match, error state, dashed outline around a weak pair.

### Tertiary (card frame colors)
Frame colors come from `FRAME_COLOR` in `src/cbir/ui_parts.py` and tag the matched card (type swatch, subtype chip, Spell/Trap medallion). Print region badges use `frame-link` blue for AE and `region-jp` red for JP.

### Neutral
- **Void** (`void`): page ground, top bar, black landing stage, step cards and code/deck tables inside tiles.
- **Panel** (`panel`): console side panes and the charcoal landing band.
- **Card** (`card`): rows, tiles, stat cells, sleeves, inputs, buttons, scan card, feature tiles.
- **Raise** (`raise`): chips, selected segment, ATK/DEF cells, landing stage glow.
- **Text** (`tx`, `tx2`, `tx3`): primary, secondary, caption. `meter-off` is the unlit meter segment and usage-bar track.
- **Ring edges:** `ring` is the 1px inset default edge; `ring-strong` is for interactive and image edges.

### Named Rules
**The Cards Own The Chroma Rule.** Outside frame-type colors, the three match-state colors and gold, the screen is neutral lapis. New accents are not added.

**The Gold Is Chosen Rule.** Gold means "this is selected" or "do this". Selected items take a 1px inset gold edge; the primary action takes a gold fill with dark text.

**The Three-Channel Confidence Rule.** Match strength is never color alone: seal shape (filled check, outlined check, dashed question mark) plus a five-segment meter plus color. Thresholds are 20 and 8 inliers.

## Typography

**Display Font:** Cinzel 600/700 (fallback Palatino Linotype, Georgia, serif)
**Body Font:** Inter 400/500/600 (fallback Segoe UI, system-ui)
**Label/Mono Font:** JetBrains Mono 400/500 (fallback ui-monospace, Consolas)

**Character:** Cinzel gives the hero, closing line, card names and brand the engraved feel of a card title bar; Inter keeps section statements and the tool crisp; the mono makes printed codes, passcodes, timings and stats read as data.

### Hierarchy
- **Hero** (Cinzel 700, clamp 36-88px, 1.04, balanced wrap): the one landing headline on the black stage.
- **Closing** (Cinzel 700, clamp 32-64px, 1.08): the final call to action headline.
- **Section** (Inter 600, clamp 30-56px, 1.07, -0.025em): landing band statements, second clause in `tx3`.
- **Tile title** (Inter 600, clamp 24-32px, -0.02em) and **landing body** (Inter 400, 17px, 1.47, max 420px in tiles).
- **Landing stat** (Inter 600, clamp 40-64px, -0.03em).
- **Card name** (Cinzel 700, clamp 26-36px, 1.1): the matched card. **Statement** (Cinzel 700, clamp 20-26px): error headlines.
- **Brand and pane head** (Cinzel 700, 15px, +0.04-0.06em).
- **Body** (Inter 400/500, 13px, 1.5): console rows, hints, buttons; Japanese name 15px.
- **Stat** (Inter 500, 22px, tabular).
- **Code** (JetBrains Mono 400/500, 11-16px): printed codes, passcode, file name, timing, ATK/DEF, percentages.

### Named Rules
**The Cinzel Is For Names Rule.** Cinzel is only for card names, the landing hero and closing headline, error headlines and the brand. Never for buttons, chips, tile titles or body copy.

**The Mono Is Data Rule.** Anything the user might copy or compare (codes, passcodes, numbers in tables, percentages) is mono; prose and big landing stats are Inter.

## Layout

**Landing (no photo).** Content column 1160px with 24px side padding, centered. Order: fixed 48px top bar with a gold pill link; centered hero (headline, one sentence, pill CTA plus text link); a 100:52 black stage (28px radius) holding a looping demo (photo with scan beam and green polygon, then the matched card and a match pill); the scan card (max 560px, 20px radius) holding the source segmented control and input; a 2x2 grid of 28px feature tiles (24px gap, 520px tall) with a UI excerpt rising from each tile's bottom edge; a full-bleed charcoal band (`panel`) with three step cards and three stats; a closing centered CTA. Vertical rhythm is large, clamp(72px, 10vw, 120px) between bands. Below 900px grids collapse to one column with 14px gaps and tile radius 22px.

**Console (photo chosen).** Page max 1680px under the fixed 48px bar. Three columns at 2.0 : 5.9 : 2.3 with no gap; side panes are panel-filled with 1px inset dividers and 16px padding; the center has 16px to 28px side padding. From 1200px the side panes are sticky and scroll on their own. Below 1200px all three stack full-width with dividers flipped horizontal and the input preview capped at 300px. Below 640px ATK/DEF cells go full-width, candidate tiles become a snap-scrolling row with an edge fade, and a floating Results pill appears. Rhythm is 6/8/10/12/16px; touch targets are at least 42px.

## Elevation & Depth

Flat and tonal. Depth is four surface steps plus 1px inset ring edges; hover moves a ring to the stronger value, or to gold on controls, never a lift. Soft drop shadows appear only on objects that physically float: the demo photo and enlarged card on the landing stage (large, low-opacity black falloff plus a hairline), and the mobile Results pill. Gloss, not shadow, makes card images feel sleeved.

### Named Rules
**The Ring Not Shadow Rule.** Separate surfaces with an inset 1px ring or a tonal step. Soft drop shadows are reserved for objects that physically float.

**The Sleeve Gloss Rule.** Match card images sit in a card-fill sleeve (6px padding, 8px radius, `ring-strong`) with a 115deg white sheen (up to 22% white) that sweeps once on load and again on hover. The reference carousel gets the hover sweep. Reduced motion removes the sweep and the landing demo animations.

## Shapes

Two scales. The console is soft-square: 3px thumbnails, 4-5px images and chips, 6px buttons and tiles, 8px rows, stat cells and sleeves, 10px problem panel and scan photo. The landing is generous: 28px feature tiles, step cards and the black stage, 20px scan card, 14-16px inner excerpts (flush to the tile bottom, rounded on top only), 170px pills. Circles for attribute medallions, deck icons and carousel arrows. Edges are 1px inset rings; the dropzone is a 1px dashed edge. Every card image keeps the 59:86 aspect. The logo is a gold outlined eye (almond lid, iris, pupil, brow and tail) drawn at 28px in the bar, with a favicon version at `app/icon.png`.

## Components

### Top bar
Fixed 48px, void fill, 1px inset bottom edge. Eye of Wdjat mark (28px, gold line art) and Cinzel brand left. Links right at 13px, 42px tall, secondary text, hover to primary text on a card fill. Landing adds Matches, How it works and a gold pill "Scan a card"; the console shows a single Results link. On phones only the pill remains.

### Buttons
- **Shape:** 6px radius, 42px minimum height, card fill, `ring-strong` edge, 13px label.
- **Hover / Focus:** edge turns gold; focus is a 2px gold outline with 2px offset.
- **Pill (landing):** gold fill, dark text, 170px radius, 46px tall (17px label) in the hero and closing; 34px tall in the bar. Hover steps to `gold-hover`. Paired with a plain text link that underlines on hover.
- **Action (console):** the one gold-filled rectangular control (Try again, mobile Results pill), dark text. Disabled drops to 40% opacity.
- **Segmented control:** card-fill track, 7px radius, 2px padding; selected segment is raise fill with a gold inset edge.

### Scan card (landing)
Card fill, `ring-strong`, 20px radius, 22px padding, 560px max, with a 20px Inter 600 title and the same source control and dropzone used in the console. It is the only input on the landing page.

### Feature tiles and band (landing)
Four 28px card-fill tiles with a title, one sentence, and a live excerpt of the real console (photo with detection frames, printed-code table, ranked deck usage, the three confidence states) anchored to the bottom edge. The charcoal band holds three void-fill step cards (Detect, Match, Verify, each with a 48px icon well) and three large stats, with a fine-print line in `tx3`.

### Rows and candidate tiles (clickable selection)
Detected-card rows (34x50 thumb, name, meter, index in mono) and candidate tiles (84px wide, 4px padded card-fill image well, meter, two-line name) share one behavior: ring edge at rest, stronger ring on hover, gold inset edge when selected, and a click selects the matching hidden Streamlit pill. Selected items are not clickable.

### Chips and pills
Raise fill, secondary text, 5px radius, mono 12px for passcode and code chips. Role chips use green text on a 12% green tint. Deck-name chips use card fill and ring.

### Stat cells and facts bar
Two-up grid of card-fill cells with a 22px tabular figure and an 11px caption. The facts bar is a card-fill 8px strip holding attribute medallion, level, type line and ATK/DEF mono cells.

### Inputs
Dashed 1px dropzone on card fill, 8px radius, centered 12px caption, border turns gold on hover. Selects use card fill and `ring-strong` at 6px.

### Confidence meter and seal
Five 11x5px segments (2px radius; 18x6 on landing), off state `meter-off`, lit color by tier (ok, info, bad). A 22px shield seal beside the match header: filled green with check, outlined teal with check, dashed coral with question mark. A weak match also puts a dashed coral outline around the photo/reference pair.

### Scanner scene
Uploaded photo dimmed, faint 8x8 green grid, a green beam sweeping top to bottom (2.4s), corner brackets locking on, and three 40px step tiles where the active step turns gold. The landing stage runs the same idea as a 6s loop: beam, polygon fill, then the matched card and match pill fade in. All animation stops under reduced motion.

### Meta pane
Cinzel head, two stat cells, role chips, then deck rows: 30px circular icon, name, mono percentage, 3px usage bar, caption; hover is a card fill. Alt-art versions switch through hidden pills synced with the reference carousel.

### Reference carousel
Sleeve-framed, scroll-snap, grab-to-drag; 6px dots, active dot widens to 16px; 42px arrows on hover only (hidden on touch).

## Do's and Don'ts

### Do:
- **Do** build on the four lapis surface steps (void, panel, card, raise) and separate with inset 1px rings.
- **Do** reserve gold for the selected item, the logo and the single primary action (pill on the landing, action button in the console).
- **Do** keep the landing to one Cinzel headline per band end (hero, closing) and Inter for every section statement.
- **Do** use 28px tiles with a live excerpt of the real UI anchored to the bottom edge, not illustrations.
- **Do** make selectable tiles and rows clickable, with a gold inset edge for the chosen one.
- **Do** give match card images the sleeve and gloss sweep.
- **Do** show confidence through seal shape, meter and color together.
- **Do** set codes and numbers in JetBrains Mono, card names in Cinzel, everything else in Inter.
- **Do** keep touch targets at 42px or more and honor reduced motion.

### Don't:
- **Don't** use drop shadows for depth on in-flow surfaces; change the ring instead.
- **Don't** introduce accent hues beyond frame-type, match-state and gold.
- **Don't** use Cinzel for controls, tile titles or body text.
- **Don't** use gold as decoration on headings or dividers.
- **Don't** replace visuals with explanatory paragraphs.

## Not Canonized

The build carries these; they are defects, not rules for new surfaces. Small uppercase tracked captions (`.cap`, `.label`, `.mlabel`, widget labels) and the swatch caption above the card name (`.kicker`) read as eyebrows. Glyph iconography appears in the build: kanji attribute medallions, text-star level row, and arrow/triangle glyphs (`›`, `↗`, `▴`, `▾`, `‹`) inside link and button labels. Gold is used decoratively on the deck-usage bars, the landing step icons and as a hover border on every control, which stretches the selected-or-primary gold rule. PRODUCT.md and the `app/app.py` module docstring still describe the retired "Bevel" look and need a separate update.
