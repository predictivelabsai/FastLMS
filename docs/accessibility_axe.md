# Axe report

Self-assessed WCAG 2.2 AA check. Not an external audit.

Date: 5 December 2026. Tool: axe-core 4.10.3 in headless Chrome.

| Surface | Serious or critical |
| --- | --- |
| Application shell on the public user guide (`/p/en/user-guide`) | 0 after the contrast fix |
| Block authoring form (`/p/en/authoring-sample`, the same fields as the lesson block editor) | 0 |
| Exported course player (`index.html` from the web package) | 0 |

The first shell run reported serious `color-contrast` on the navigation section labels, the sign-in link and the version line. Those colours were `#7A8A86` and `#9aa7a4` on the light background, below 4.5:1. They now use `--ink-muted` (`#5F706C`), which is about 5:1 on the page background.

The live lesson editor at `/app/author/blocks/{id}` requires a signed-in author, so this run used the public form with the same controls and the same application shell. A manual NVDA and VoiceOver pass is not part of this report.
