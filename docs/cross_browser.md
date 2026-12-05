# Cross-browser check

Playwright opened the exported course player and the block-authoring form in Chromium (system Chrome), Firefox 159 and WebKit 27.2. Each surface was captured at 1280×800 and 390×844. None of the twelve pages grew wider than the viewport.

Screenshots are in this directory: `{chromium,firefox,webkit}-{player,authoring}-{desktop,mobile}.png`.

The player stacks the lesson list above the lesson on the narrow viewport. The authoring form keeps its labels and the Add block control. This is a layout check, not a substitute for the axe report in `docs/accessibility_axe.md`.
