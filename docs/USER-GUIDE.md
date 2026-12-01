# Install, use, update and uninstall

## Verify the download

Use the SHA-256 file from the same release:

    $expected = (Get-Content .\Hamage-Video-Downloader-v1.0-Stable.zip.sha256).Split(' ')[0]
    $actual = (Get-FileHash .\Hamage-Video-Downloader-v1.0-Stable.zip -Algorithm SHA256).Hash
    if ($actual -ne $expected) { throw 'Checksum mismatch' }

A digest detects corruption; it is not a code signature.

## Install

Extract everything into a folder you will keep. Run Hamage-Kur.exe, then use Load unpacked on each browser's extension management page and choose extension. These are separate steps: registering the helper does not install the browser extension.

Native registration is per Windows user for both browsers. The helper copies its complete runtime and FFmpeg tools to its own versioned runtime. The legacy data-folder name **%LOCALAPPDATA%\HamageVideoDownloader-v0.4** is retained for compatibility; it does not indicate the current software version.

## Download

1. Start the video in a normal supported page.
2. Open Hamage and scan. Use site access to grant only observed, necessary media hosts.
3. For HLS/DASH, analyze the stream and select an available quality/audio option.
4. Choose original format or an output format and select Download.
5. In Downloads, manage the queue, cancel, retry or open the completed file's folder.

The original MP4/WebM path uses the browser's downloads. Conversion/HLS/DASH requires the helper. Speed/ETA may be unavailable during merging/encoding. Size/duration are never guessed. Retry requires the source tab and still-valid access. Signed links may expire.

## Update safely

Verify and extract a new release separately. Run its installer; select its extension folder in Chrome and Edge. Confirm helper connection before removing old extracted files. Existing settings and completed files are preserved. Do not overwrite only an EXE or detach it from _internal.

## Uninstall

Remove Hamage from both browser extension pages, then run Hamage-Kaldir.exe. It unregisters the helper; it does not erase completed downloads, settings or all stored runtime copies. After closing Hamage processes and backing up anything you need, you may manually remove its extracted application and local helper data. Never remove your download folder just to uninstall the application.

## Troubleshooting

- **Helper disconnected:** run the installer from the fully extracted package, check the browser extension is enabled and reopen Hamage.
- **Missing FFmpeg:** restore the complete verified release. The packaged helper deliberately does not fall back to an arbitrary PATH executable.
- **Network/certificate error:** check connectivity and normal Windows trust/issuer services. Do not disable certificate checks or security protections.
- **Access denied:** rescan an authorized page; the helper does not forward cookies/Authorization or bypass 401/403.
- **No result:** play the video, scan again, and inspect requested site access. DRM, encrypted/live streams and YouTube are excluded.
