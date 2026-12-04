# Hamage Video Downloader

A local video download assistant for **Chrome and Microsoft Edge on Windows**.

[Türkçe](README.tr.md) · [User guide](docs/USER-GUIDE.md) · [Privacy](PRIVACY.md) · [Security](SECURITY.md)

[Install from the Chrome Web Store](https://chromewebstore.google.com/detail/hamage-video-downloader/achblabecohkjkaonehondnlhalmcgll)

![Hamage detecting a public video in the Turkish dark interface](docs/screenshots/popup-dark.png)

## What it does

- Finds HTML5 video and ordinary MP4/WebM media requests when you ask it to scan.
- Groups related sources and available quality variants; media fragments are not offered as standalone videos.
- Analyzes **unencrypted, on-demand HLS/M3U8 and DASH/MPD**. The local helper downloads and joins separate video/audio tracks.
- Saves MP4/WebM video or MP3/M4A/WAV audio. Compatible codecs are copied; conversion is used when needed.
- Offers a queue with **1–3 concurrent jobs**, cancellation, retry and opening the output folder.
- Shows previews and available resolution, duration and size metadata. Unknown values stay unknown. Download speed/ETA appear when available; stream progress is segment-based.
- Includes Turkish/English, light/dark/system themes, local status notices, toolbar badges and helper connection status.

**Not supported:** YouTube downloading, live streams, DRM, encrypted media or bypassing authentication/access restrictions. Compatibility depends on the site and manifest structure. Download only content you are entitled to save.

## Requirements

- Windows x64; Windows 11 was tested in a clean environment. Windows 10 x64 is a compatibility target, not independently clean-tested.
- Chrome or Edge; the manifest declares Chromium **116+** as its minimum.
- Space for the extracted application, final media and temporary download/conversion files.
- No separate Python, Node.js or FFmpeg installation is needed for the packaged application.
- Internet access to the selected media hosts and normal Windows certificate-chain services.

The Windows executables in the manual ZIP are not advertised as code-signed.

## Install

### Chrome Web Store (recommended for Chrome)

1. Install [Hamage Video Downloader](https://chromewebstore.google.com/detail/hamage-video-downloader/achblabecohkjkaonehondnlhalmcgll) from the Chrome Web Store. Developer mode is not needed.
2. For direct MP4/WebM downloads, choose **Original** format and leave the extension's custom output folder unset. Chrome handles the download without the Windows helper.
3. Install the separate Windows helper only if you need supported unencrypted, on-demand HLS/DASH downloads, audio/video merging, conversion or a custom output folder in Hamage. Download the separate [Windows Helper v1.0.1](https://github.com/HMahmut/Hamage-Video-Downloader/releases/tag/v1.0.1), verify its SHA-256, extract the entire ZIP and run **Hamage-Kur.exe**. The installer automatically registers the Chrome Web Store and Edge Add-ons IDs as well as the development ID. Reopen the extension and check the helper connection. See the [setup guide](docs/chrome-web-store/NATIVE-SETUP.md).

Microsoft Edge Add-ons submission is under review; until a public listing is available, use the manual installation option below for Edge.

### Manual ZIP (Chrome or Microsoft Edge)

1. Download the Stable ZIP and its matching SHA-256 file from [v1.0.0](https://github.com/HMahmut/Hamage-Video-Downloader/releases/tag/v1.0.0). Verify the digest before extracting.
2. Extract the **entire** archive to a permanent folder. Keep both `_internal` directories and the bundled tools.
3. In Chrome, open `chrome://extensions`; in Edge, open `edge://extensions`. Enable Developer mode, select **Load unpacked**, and choose the extracted **extension** folder.
4. If you need the helper features listed above, run **Hamage-Kur.exe** to register it for your Windows account. Reopen Hamage and check that the helper is connected and FFmpeg is available.

Keep the extracted folder: an unpacked extension loads its files from there. Do not disable browser or Windows security protections to install the application.

## Use

Open a supported video page, start the video, open Hamage and select **Scan videos**. Grant only the observed media sites you want to use. Analyze HLS/DASH sources to reveal available qualities/audio choices, select an output and download. Open **Downloads** to manage jobs.

Original MP4/WebM downloads use the browser download API. HLS/DASH processing and conversion use the local helper. Some sites require access the helper cannot provide; 401/403 responses are not bypassed. Keep the source tab open for retries.

![Updated Downloads manager version header](docs/screenshots/manager-header.png)

![Existing language and theme controls](docs/screenshots/settings-dark.png)

Screenshots show the actual v1.0 interface in Turkish, without personal download history. Public demo thumbnail attribution: © copyright Blender Foundation | www.sintel.org, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) ([source](https://durian.blender.org/sharing/)). See [screenshot notes](docs/SCREENSHOTS.md).

## Update and remove

Chrome updates the Web Store extension independently of the Windows helper. For a manual ZIP update, extract and verify the new release separately, then load its extension folder in each browser where you use it. If you use the helper, run the new installer and verify the connection. The v1.0.1 helper installer automatically registers the supported extension IDs on installation and reinstallation. The manual ZIP and helper have no automatic updater.

Remove the extension from each browser where it is installed. If you installed the helper and no longer need it, run **Hamage-Kaldir.exe**. The uninstaller removes native registrations; completed downloads, local settings and runtime copies are preserved. See the [full guide](docs/USER-GUIDE.md) before manually removing data.

## Privacy, limitations and release evidence

No telemetry backend is implemented. Media addresses may be held locally for active jobs/retries; a bounded history and output-file index remain on this device. Posters, media transfers and OS certificate-chain retrieval can make network requests. The helper does not receive browser cookies or Authorization headers. Browser-managed downloads follow the browser's own session policy.

The Downloads manager header now correctly displays **v1.0 Stable**, consistent with the 1.0.0 extension manifest. The separately distributed Windows helper is available as v1.0.1.

Previous validation covered media workflows and clean Windows operation. The final TLS fix passed five sequential public-video downloads and an untrusted-certificate rejection. These results do not guarantee every site or codec. See [validation scope](docs/VALIDATION.md).

## Optional support

Every feature is **free**, with no paid tier, advertising, donation requirement or commercial usage quota. Donations do not unlock features or priority access. Existing technical and safety limits still apply.

If you would like to support development voluntarily: [Buy Me a Coffee](https://buymeacoffee.com/hamagesf). Opening this optional external link is your choice; the provider's terms and privacy policy apply.

## Source and licenses

Hamage's own extension/helper source is **MIT** licensed. **This does not relicense the bundled FFmpeg/FFprobe**, which are **GPL-2.0-or-later** in this custom GPL-enabled build. The distribution is multi-license.

The Stable ZIP contains the complete corresponding FFmpeg/dependency source archives, pinned recipes, source hashes and license notices under **ffmpeg-source-build/**. They are delivered with the binaries, not merely offered by email. [Build guide](docs/BUILDING.md) · [Third-party notices](THIRD-PARTY-NOTICES) · [Source compliance](docs/SOURCE-COMPLIANCE.md).
