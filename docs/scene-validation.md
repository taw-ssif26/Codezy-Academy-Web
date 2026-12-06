# Homepage visual reference and validation

The visual reference is the user's public ClubOS repository, inspected from source and its Light, Dark, Effects and mobile screenshots. Codezy adapts the reference's pearl/bottle-green Light mode, deep-green/brass Dark mode, amber terminal Effects mode, Bodoni Moda / Hanken Grotesk / JetBrains Mono typography, floating ticket-like artifact, editorial marquee, restrained borders and motion. The pass is an illustrative Codezy composition, not a real ticket or a claim that a service is available. Codezy's orbital navigation and actual learning content remain distinct.

## Checks performed

- Visually inspected all three modes at 1440px and Dark mode at 390px in Chromium.
- Confirmed theme selection and persistence after reload; Effects uses the locally hosted mono font, grid, scanlines, pointer atmosphere and optional moving pass scan.
- Confirmed the desktop orbital navigation uses real links, the Courses link navigates and receives `aria-current`; the mobile menu opens and Escape returns focus.
- Confirmed Lab arrow-key selection, team dialog open / Escape / focus restoration, and the scroll indicator changing on scroll.
- Checked no document-level horizontal overflow at 320, 390, 768, 1024 and 1280px. Reduced-motion emulation disables the pass animation.
- Ran TypeScript checking and a production build after changes.

## Limits

This is a targeted scene check, not a complete WCAG audit, screen-reader or real-device test, cross-browser verification, or measured Core Web Vitals report. CSS scroll timelines and reduced-data detection are progressive enhancements and browser support varies. The platform remains incomplete; see the implementation plan. Live payments are not claimed.
