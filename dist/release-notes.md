## Afterdark Cloud 4.7.1 — Native app icon gallery

- **Themes → App icons (250)**: 250 bundled app icons in 12 categories, with search, responsive previews and pagination.
- Select an icon and apply it directly to the app window, tray and existing desktop/Start shortcuts. Your selected icon persists through restarts and updates. Import custom ICO and reset default remain available.
- The gallery opens from Themes, the tray, or the My Library settings. At most 20 previews are loaded at a time; no extra background process or network requests are needed.
- Includes the 4.7.0 full-window aerial F1 background fix, all 313 existing themes and existing browser/profile/updater behavior.
- Source-based rebuild from the exact 4.6.9 source. All 250 original ICO payloads and preview resource hashes verified, native search/layout/routing and theme/updater regression tests passed; Windows native resource and hidden-picker self-test runs before release. Live Windows/WebView2 visual appearance and taskbar caching still need on-device confirmation. New icon motifs adapted from Lucide 0.468.0 (ISC, Feather MIT), with notices installed locally.

The installer remains a single verified Windows EXE within the existing 32 MiB updater size limit. Compressed staging pieces are reassembled and SHA-256 checked before publication.
