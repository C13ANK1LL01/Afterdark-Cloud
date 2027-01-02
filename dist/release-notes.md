## Afterdark Cloud 4.6.9

- Recreated Lusail's 4K background from the mapped route. The new image is an original AI photographic-style reconstruction (3840 × 2160 output from a 1672 × 941 original), not real satellite photography. The SVG track fallback remains intact.
- Themes is now inset in its own native area, not over SoundCloud controls, with DPI-aware layout.
- Themes → Change app icon / Reset app icon supports a local ICO, persists through updates and refreshes the window, tray and existing desktop/Start menu shortcuts. Already-pinned taskbar icons can require unpinning and repinning.
- Themes → Text colour: Default, Match current theme, Ice blue, Violet, Mint green, Rose and Gold. The preference persists and avoids protected controls and sign-in screens.

Retains all 313 published themes, the 180 circuit maps, current aerial themes, circuit preview, and existing automatic updater. Unavailable unpublished circuit edits from a separate draft are not included.

Validated with Windows PE cross-compilation, simulated native geometry at multiple DPI settings, app and theme logic, ICO validation, HTTP handler, catalog and update manifest tests. Live Windows/WebView2 rendering is not independently verified.

The installer in this release is the exact approved review build. It is stored compressed in the repository and decompressed with SHA-256 verification by the release workflow; users still receive the normal Windows installer.
