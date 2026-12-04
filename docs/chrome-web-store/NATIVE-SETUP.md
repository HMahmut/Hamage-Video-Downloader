# Native Messaging — Windows helper setup

## Recommended: Windows Helper v1.0.1 (Chrome and Edge)

Direct MP4/WebM downloads in Original format with default output settings do not need the helper.

For advanced features:
1. Download the complete [Windows Helper v1.0.1 release](https://github.com/HMahmut/Hamage-Video-Downloader/releases/tag/v1.0.1) and its matching SHA-256 file.
2. Verify the ZIP checksum, extract all files to a permanent folder and run **Hamage-Kur.exe** for your Windows account.
3. Reopen the extension and select **Downloads → Check connection**.

The installer automatically registers the exact Chrome Web Store, Microsoft Edge Add-ons and development IDs in the native host manifest and helper configuration. Manual registration is not needed, including after reinstalling v1.0.1. Do not add wildcard origins or disable Windows/browser security protections. The executables are unsigned; the package includes corresponding source and license notices.

**Türkçe:** Gelişmiş özellikler için yukarıdaki v1.0.1 ZIP paketini ve SHA-256 dosyasını indirin, özeti doğrulayın, paketin tamamını çıkarın ve Hamage-Kur.exe dosyasını çalıştırın. Eklenti kimlikleri otomatik kaydedilir. Eklentiyi yeniden açarak İndirmeler → Bağlantıyı kontrol et seçeneğini kullanın. Kaynak biçimi ve varsayılan çıktı ayarlarıyla doğrudan MP4/WebM indirmeleri yardımcı gerektirmez.

Browser integration was tested using unpacked extension copies in isolated Chrome for Testing and Edge profiles. Store-installed end-to-end verification is a separate check; the Edge submission is under review.

## Legacy v1.0.0 only — manual registration

The following historical instructions apply only to the older Stable helper. Prefer v1.0.1 for store extensions.

The extension always connects to `com.hamage.video_downloader`; it does not hardcode its own ID. The store ZIP omits the development manifest `key`. No guessed ID, placeholder origin or wildcard is installed.

After the user approves the first dashboard upload, note the actual assigned 32-character item ID. Production registration must match that ID in BOTH the native host manifest's `allowed_origins` and helper `config.json`'s `allowedOrigins`. Updating only the manifest does not work because the helper also checks Chrome's caller-origin argument.

1. Install the existing official Stable helper from the complete release ZIP (verify its SHA-256, then extract all files and run `Hamage-Kur.exe`). No Python, compiler, developer tools or system FFmpeg required. Do not distribute isolated EXEs without their sources/licenses/runtime.
2. Close active Hamage jobs and its popup/manager. The binder must run with no Hamage jobs being started concurrently. It does not kill any process.
3. From this folder, use Windows PowerShell: ` .\Register-StoreExtension.ps1 -ExtensionId 'THE_ACTUAL_STORE_ID' -WhatIf` (replace the entire placeholder; valid IDs contain exactly 32 lowercase letters a–p). Then run the same command without `-WhatIf` to apply. The placeholder is documentation only; the script rejects it.
4. Reopen the store extension, check the helper connection, and test one authorized direct download plus one authorized stream if available. Keep the source tab open.

The script verifies the exact approved Stable helper SHA-256 and rejects linked paths, unexpected host names, out-of-root binaries and wildcard/invalid origins. It changes only the two existing JSON files, preserves existing exact dev/Edge origins, disables loopback testing, backs up both JSON files and restores them if writing fails. It does not change machine/browser policy, execution policy, registry registrations or compiled binaries. Windows PowerShell 5.1-compatible. `-InstallDirectory` is for a custom/fake fixture root, still subject to path/binary checks.

Do not bypass an organization/Windows script policy. If Windows blocks the script, have the owner review/approve the file with their normal controls or apply the documented exact-origin JSON edit manually. Existing host registry locations must point to the manifest set up by Hamage-Kur.exe. Administrative privileges should not be needed for this per-user setup.

Reinstalling Hamage-Kur.exe currently resets allowed origins to the development ID. Run the binder again afterward. Store and development extensions can coexist, but share the helper's settings/jobs: do not use both simultaneously for the same work. Removing the store extension alone does not uninstall the helper or remove videos. Use Hamage-Kaldir.exe to unregister the helper if no longer needed. Backups are intentionally retained for rollback; do not automatically delete user installation data.

This section documents the legacy v1.0.0 helper only. The old binder is not required for v1.0.1.
