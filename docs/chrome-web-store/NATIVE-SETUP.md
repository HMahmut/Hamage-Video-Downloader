# Native Messaging — production ID handoff

The extension always connects to `com.hamage.video_downloader`; it does not hardcode its own ID. The store ZIP omits the development manifest `key`. No guessed ID, placeholder origin or wildcard is installed.

After the user approves the first dashboard upload, note the actual assigned 32-character item ID. Production registration must match that ID in BOTH the native host manifest's `allowed_origins` and helper `config.json`'s `allowedOrigins`. Updating only the manifest does not work because the helper also checks Chrome's caller-origin argument.

1. Install the existing official Stable helper from the complete release ZIP (verify its SHA-256, then extract all files and run `Hamage-Kur.exe`). No Python, compiler, developer tools or system FFmpeg required. Do not distribute isolated EXEs without their sources/licenses/runtime.
2. Close active Hamage jobs and its popup/manager. The binder must run with no Hamage jobs being started concurrently. It does not kill any process.
3. From this folder, use Windows PowerShell: ` .\Register-StoreExtension.ps1 -ExtensionId 'THE_ACTUAL_STORE_ID' -WhatIf` (replace the entire placeholder; valid IDs contain exactly 32 lowercase letters a–p). Then run the same command without `-WhatIf` to apply. The placeholder is documentation only; the script rejects it.
4. Reopen the store extension, check the helper connection, and test one authorized direct download plus one authorized stream if available. Keep the source tab open.

The script verifies the exact approved Stable helper SHA-256 and rejects linked paths, unexpected host names, out-of-root binaries and wildcard/invalid origins. It changes only the two existing JSON files, preserves existing exact dev/Edge origins, disables loopback testing, backs up both JSON files and restores them if writing fails. It does not change machine/browser policy, execution policy, registry registrations or compiled binaries. Windows PowerShell 5.1-compatible. `-InstallDirectory` is for a custom/fake fixture root, still subject to path/binary checks.

Do not bypass an organization/Windows script policy. If Windows blocks the script, have the owner review/approve the file with their normal controls or apply the documented exact-origin JSON edit manually. Existing host registry locations must point to the manifest set up by Hamage-Kur.exe. Administrative privileges should not be needed for this per-user setup.

Reinstalling Hamage-Kur.exe currently resets allowed origins to the development ID. Run the binder again afterward. Store and development extensions can coexist, but share the helper's settings/jobs: do not use both simultaneously for the same work. Removing the store extension alone does not uninstall the helper or remove videos. Use Hamage-Kaldir.exe to unregister the helper if no longer needed. Backups are intentionally retained for rollback; do not automatically delete user installation data.

**Not yet verified:** actual store-assigned-ID Chrome handshake and store-installed end-to-end download. No store item exists before approved upload. Local fixture/WhatIf tests are not a substitute for this final check.
