## Afterdark Cloud 4.7.0 — F1 aerial background fill

- Aerial circuit themes now use a full-window background layer and proportional cover scaling instead of fitting a fixed 16:9 box.
- Circuit preview uses the same cover scaling. At unusual aspect ratios, the edges of the aerial image may be cropped.
- Existing SVG fallback, theme catalog, SoundCloud controls, updater, browser profile and other 4.6.9 behavior are retained.

This candidate is a narrowly scoped binary patch of the SHA-256-verified 4.6.9 release because the original current source archive was unavailable. Both embedded rendering scripts, installer version markers, updater version string and PE checksum were checked. Automated script syntax and simulated rendering-logic checks passed; live Windows/WebView2 behavior has not yet been verified. The previous 4.6.9 release remains available for rollback.
