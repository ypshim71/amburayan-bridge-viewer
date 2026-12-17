---
name: Amburayan Bridge Review
description: Desk review instrument for the Amburayan Bridge exterior model, drawings and site
colors:
  paper: "#ffffff"
  paper-dark: "#1a1a19"
  ink: "#111111"
  ink-dark: "#eeeeee"
  graphite: "#555555"
  graphite-dark: "#aaaaaa"
  trace: "#d8d8d4"
  trace-dark: "#2b2b29"
  site-yellow: "#ffe600"
typography:
  body:
    fontFamily: "system-ui, \"Noto Sans KR\", sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.55
  title:
    fontFamily: "system-ui, \"Noto Sans KR\", sans-serif"
    fontSize: "15px"
    fontWeight: 600
  label:
    fontFamily: "system-ui, \"Noto Sans KR\", sans-serif"
    fontSize: "14px"
    fontWeight: 400
  note:
    fontFamily: "system-ui, \"Noto Sans KR\", sans-serif"
    fontSize: "12px"
    fontWeight: 400
  data:
    fontFamily: "system-ui, \"Noto Sans KR\", sans-serif"
    fontSize: "12.5px"
    fontWeight: 400
    fontFeature: "\"tnum\""
rounded:
  none: "0px"
  pill: "18px"
spacing:
  xs: "4px"
  sm: "8px"
  md: "14px"
  lg: "20px"
components:
  button:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "0 14px"
    height: "40px"
  tab-top:
    textColor: "{colors.graphite}"
    padding: "0 14px"
    height: "44px"
  tab-top-active:
    textColor: "{colors.ink}"
  pill-sub:
    textColor: "{colors.graphite}"
    rounded: "{rounded.pill}"
    height: "36px"
  pill-sub-active:
    backgroundColor: "{colors.ink}"
    textColor: "{colors.paper}"
    rounded: "{rounded.pill}"
  pick-panel:
    backgroundColor: "{colors.paper}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "10px 44px 10px 14px"
---

# Design System: Amburayan Bridge Review

## Overview

**Creative North Star: "The Drafting Table"**

The app is a desk where an engineer lays the DPWH drawing, the 3D model and the site side by side and checks one against the other. The interface behaves like drafting equipment: white paper, black ink lines, square corners, numbers set in tabular figures, and one marker colour used sparingly. The model and the drawings are the subject; the chrome around them is thin, quiet and precise.

Density is that of a working tool, not a presentation: 40 px controls, 14–15 px labels, compact tables of stations and elevations. Character lives in the precision of the details (station-named views, honest notes on datum and provenance), not in decoration.

The light/dark switch follows the system (`light-dark()`), so every neutral has a paired dark value.

**Key Characteristics:**
- White paper, black ink, square corners, 1 px rules.
- One marker colour (Site Yellow) for selection and focus, never as a fill for large areas.
- Tabular numerals for every station, elevation and residual.
- Thin chrome; the 3D view or drawing takes all remaining space.

## Colors

A near-monochrome drafting palette with a single highlighter.

### Primary
- **Site Yellow** (#ffe600): the marker. Left rule of the member pick panel, focus ring in dark mode. It flags "this is what you selected". Never body text, never a background block.

### Neutral
- **Paper** (#ffffff / dark #1a1a19): page, sidebar, panels and buttons.
- **Ink** (#111111 / dark #eeeeee): text, button borders, active tab underline, filled active pill, focus ring in light mode, checkbox accent.
- **Graphite** (#555555 / dark #aaaaaa): secondary text, notes, table headers, inactive tabs.
- **Trace** (#d8d8d4 / dark #2b2b29): 3D viewport background, dividers, table rules, inactive pill borders.

### Named Rules
**The Highlighter Rule.** Site Yellow marks the current selection or focus and nothing else. If two things on a screen are yellow, one of them is wrong.

**The Paired Neutral Rule.** Every neutral is declared with `light-dark()`; a colour without a dark pair is a bug (the checkbox accent #111 is one today).

## Typography

**Body Font:** system-ui (with "Noto Sans KR", sans-serif)

**Character:** The operating system's own face, so Korean and English drawing terms sit together without a webfont download. Hierarchy comes from weight and small size steps, not from display type.

### Hierarchy
- **Title** (600, 15px): sidebar section headings (시점 / 표시 / 지형), details summaries.
- **Body** (400, 16px, line-height 1.55): base; checkbox labels at 15px.
- **Label** (400, 14px): buttons, definition lists, paragraphs in the sidebar, pick panel.
- **Data** (400, 12.5px, tabular numerals): station/elevation/residual tables.
- **Note** (400, 12px): provenance notes, attributions, status messages.

### Named Rules
**The Tabular Figures Rule.** Any number a reviewer compares (station, elevation, residual, offset) uses tabular numerals so columns line up.

## Layout

- **Shell:** a column of top tab bar, then content filling the rest of the viewport (`100dvh`).
- **3D tab:** a two-column grid, viewport `minmax(0,1fr)` plus a 320 px sidebar with a 1 px Trace left rule and 22/20 px padding.
- **Overlays:** sit in the viewport corners at a 12–16 px inset.
  - Pick panel: bottom-left.
  - Viewer hint: bottom-right.
  - Cesium control panel: top-left, 250 px wide.
- **Narrow screens (≤800 px):**
  - The grid stacks, and the viewport becomes a sticky 45 dvh band on top.
  - The sidebar scrolls beneath it.
  - The project buttons wrap under the tabs.
  - The viewer hint is hidden.
- **Spacing:** steps of 4, 6, 8, 10, 14, 18 and 22 px. Use 8 px between grouped controls and 18 px before a new section heading.

## Elevation & Depth

Flat by default. Depth comes from 1 px rules and the Trace viewport background, not from shadows.

The only shadow is on the floating Cesium control panel (`0 1px 4px #0004`), because it sits over imagery. Story cards respond to hover with an inset 2 px ink ring instead of lifting.

### Named Rules
**The Paper-on-Table Rule.** Panels are paper laid flat on the table. Only something floating over a live map may cast a shadow.

## Shapes

Square corners everywhere in the app shell: buttons, panels, story cards and the pick panel.

The one deliberate exception is the second-level switch, which uses 18 px pill radius so it reads as a different control level from the underlined top tabs.

Borders are 1 px solid, except in two places:
- the 3 px underline on the active top tab;
- the 4 px Site Yellow left rule on the pick panel.

## Components

### Buttons
- **Character:** drafting-tool plain.
- **Shape:** square (0px), 1 px Ink border, Paper fill, 40 px min height, 0 14 px padding.
- **Focus:** 3 px outline in the focus colour (Ink in light mode, Site Yellow in dark mode), offset 2 px.
- **Compact variant:** project open/save buttons are 34 px high at 13 px text; Cesium view buttons are 30 px high.

### Navigation
- **Top tabs:** text tabs 44 px high at 15 px, Graphite at rest and Ink on hover. The active tab is Ink, 700 weight, with a 3 px Ink underline.
- **Second-level switch:** 36 px pills with a Trace border. The active pill is filled Ink with Paper text.
- Navigation is two levels at most.

### Cards / Containers
- **Story card:** a 1 px Ink border, with a 16:9 thumbnail above a 13 px title and a 12 px Graphite caption.
  - Hover adds an inset 2 px Ink ring.
  - An unavailable card takes a dashed Graphite border.
- **Details:** a 40 px summary row in Title weight that reveals a definition list or table.

### Inputs / Fields
- **Checkbox:** 20 px, accent Ink, in a 40 px label row with a 14 px colour swatch (1 px inset Graphite ring) identifying the member group.
- **Range:** full-width, accent Ink.
- **Select (Cesium):** inherits the font, max 160 px.

### Member Pick Panel (signature)
- Paper panel, bottom-left over the viewport.
- 4 px Site Yellow left rule; 14 px text; max width min(420px, 80%).
- 32 px × close button; announced with `aria-live`.
- This is where "basis" (drawing vs photo estimate) is read, so its rows should stay labelled and rounded.

## Do's and Don'ts

### Do:
- **Do** keep the app shell's palette (Paper, Ink, Graphite, Trace, Site Yellow) and system-ui font as the authority for every tab.
- **Do** use tabular numerals and right-aligned numeric columns for stations and elevations.
- **Do** keep controls at 40 px minimum (34 px only in the compact top row) with the 3 px focus outline.
- **Do** state datum, source and estimate status in a Note-size line next to the thing it qualifies, and keep the Sentinel attribution visible.

### Don't:
- **Don't** introduce new accent colours or fonts. The tabs imported from the artifact (`app/src/tabs/tabs.css`: grey #e9eaec page, Geist, accent #ff4f00, 8–10 px radii) are a legacy system to converge onto this one, not a second reference.
- **Don't** signal an active state by changing font size; use weight plus underline or fill.
- **Don't** use Site Yellow as a fill, a text colour or a decorative stripe.
- **Don't** add shadows to panels that sit on the page rather than over live imagery.
- **Don't** use Google map imagery as a texture or decoration.
