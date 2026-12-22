---
name: artifact-diagrams
description: Create architecture diagrams as Open Artifacts. Use when asked for an architecture diagram, a system/layer flow, or how a build/request flows through a codebase, delivered via the Artifact tool.
---

# Architecture diagrams

1. Read the code first. Before drawing, explain the wiring in 5-10 lines (what builds what, in what order) and wait for the user to confirm.
2. Answer one question, e.g. "how is X built / how does a request flow". Do not draw an inventory of every file or module.
3. Deliver it as an Open Artifacts Page with the Artifact tool, following the open-artifacts skill and its diagrams reference. Draw the figure as inline SVG. No Mermaid, no libraries.
4. Before writing SVG, plan the grid in a short list: each box with its column and row. Then use only these numbers:
   - Box: 240 wide, 64 high, rx 8.
   - Column x: 40, 360, 680, 1000 (80 gap between boxes).
   - Row y: 40, 200, 360, 520, 680 (96 gap, room for an arrow label).
   - viewBox: wide and tall enough for every box plus 40 margin. Never shrink boxes or gaps to fit.
5. Layout:
   - Top to bottom. One box per layer, not per file or module.
   - Parallel paths are side-by-side columns, each in a titled section: a rounded rect 24 outside its boxes, title 20 above it.
   - Shared things go in a row underneath, centred under the columns that feed them.
6. Arrows:
   - Only straight down within a column (bottom centre to top centre of the next box), or straight across within a row (edge centre to edge centre).
   - Never diagonal, never through a box, never crossing another arrow. If an arrow would need to, move a box to a different grid point instead.
   - Every arrow gets a 1-3 word label, placed 8 to the right of a vertical arrow's midpoint or 8 above a horizontal one. Never on the line.
7. Text:
   - Box text: a title plus at most one short line, about 26 characters per line max, centred. Never truncate: shorten the words instead.
   - NO EM DASHES anywhere: in box text, arrow labels, tables and the reply. Use hyphens, commas, colons or parentheses instead. This is strict.
8. Put detailed lists (modules per host etc.) in a table below the figure.
9. Before replying, check your plan: no two boxes share a grid point, every arrow joins boxes in the same column or row, and nothing falls outside the viewBox.
10. If a diagram artifact already exists for this, update it instead of making a new one.
