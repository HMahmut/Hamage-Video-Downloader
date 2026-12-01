# Privacy / Gizlilik

Hamage has no application telemetry, analytics backend or remote updater. Media URLs (including signed parameters), metadata and job state may be held in local session storage/native memory for active work or retry. Completed jobs remove their source URL/page/permission fields. A bounded local history and file index may retain titles, filenames and folder paths; this is not a claim that no personal information is ever stored.

The extension does not read/store browser cookies or Authorization headers or forward them to the helper. Browser-managed downloads remain subject to the browser's normal session policy. Native requests omit Cookie/Authorization/Referer. Posters may be loaded without referrer. Downloads and normal Windows certificate-chain/issuer resolution make necessary network connections.

No URL/token/header logging is implemented. Clear removes tab/session data and unused site grants. Removing the extension removes its browser storage. Helper unregistration preserves completed files/settings. Owned temporary media/installation workspaces are cleaned normally and recovered safely when reused after a crash; unrelated files/processes are not cleaned.

Türkçe: Telemetri veya uzaktan güncelleme sunucusu yoktur. İş adresleri/metadata yerel oturumda/bellekte, sınırlı geçmiş ve dosya eşlemeleri cihazda tutulabilir. Çerez/Authorization yardımcıya aktarılmaz; tarayıcı indirmeleri kendi oturum kurallarına tabidir. Posterler, medya ve normal sertifika zinciri işlemleri ağ kullanabilir. Kaldırma videolarınızı ve yardımcı ayarlarını otomatik silmez. DRM veya erişim korumaları atlatılmaz.
