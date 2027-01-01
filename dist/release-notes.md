# Afterdark Cloud 4.6.6

- Improved memory management: render only the active library view, lazy-load Settings thumbnails, unbind previous player callbacks and cancel stale retries, and release detached page styling records.
- All 180 full-size circuit backgrounds now use live, isolated SVG rendering that adapts to the display resolution, with the existing image-backed rendering as a fallback.
- Rebuilt all 180 native 32×32 circuit menu icons at 16× supersampling for cleaner outlines, and simplified Settings previews to the current vector paths. The menu size is unchanged.
- All 313 theme records, circuit geometry, pit lanes, estimate labels, transparent header and inset Themes button are preserved.
- Passed offline script, artwork and binary checks. Live Windows WebView2 appearance, playback, and process-wide RAM measurements remain pending.
