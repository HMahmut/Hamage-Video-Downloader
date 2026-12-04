# Hamage Video Downloader

**Windows üzerinde Chrome ve Microsoft Edge için** yerel video indirme yardımcısı.

[English](README.md) · [Kullanım rehberi](docs/USER-GUIDE.tr.md) · [Gizlilik](PRIVACY.md) · [Güvenlik](SECURITY.md)

[Chrome Web Store’dan yükle](https://chromewebstore.google.com/detail/hamage-video-downloader/achblabecohkjkaonehondnlhalmcgll)

![Hamage koyu arayüzünde herkese açık video algılama](docs/screenshots/popup-dark.png)

## Özellikler

- Kullanıcı tarama istediğinde HTML5 video ve normal MP4/WebM isteklerini algılar.
- İlgili kaynakları ve mevcut kalite çeşitlerini gruplandırır; medya parçalarını bağımsız video olarak sunmaz.
- **Şifresiz, isteğe bağlı HLS/M3U8 ve DASH/MPD** yayınlarını analiz eder. Yerel yardımcı ayrı ses/görüntü parçalarını indirip birleştirir.
- MP4/WebM video ve MP3/M4A/WAV ses çıktısı verir. Uyumlu kodekler kopyalanır, gerektiğinde dönüştürülür.
- Kuyruk, **1–3 eş zamanlı iş**, iptal, yeniden deneme ve çıktı klasörünü açma sunar.
- Önizleme ve mevcut çözünürlük/süre/boyut bilgisini gösterir. Bilinmeyen değerler tahmin edilmez. Hız ve kalan süre mümkün olduğunda gösterilir; akış ilerlemesi parça sayısına dayanır.
- Türkçe/İngilizce, açık/koyu/sistem teması, yerel durum bildirimleri, araç çubuğu rozeti ve yardımcı bağlantı durumu içerir.

**Kapsam dışı:** YouTube indirme, canlı yayın, DRM, şifreli medya ve kimlik doğrulama/erişim korumalarını atlatma. Uyumluluk siteye ve manifest yapısına bağlıdır. Yalnız kaydetme hakkınız olan içerikleri indirin.

## Gereksinimler

- Windows x64. Windows 11 temiz ortamda test edildi; Windows 10 x64 uyumluluk hedefidir, ayrıca temiz kurulum testi yapılmadı.
- Chrome veya Edge; manifestte belirtilen alt sınır Chromium **116+**.
- Uygulama, tamamlanan medya ve geçici indirme/dönüştürme dosyaları için boş disk alanı.
- Paketli kullanımda ayrıca Python, Node.js veya FFmpeg kurmak gerekmez.
- Seçilen medya sitelerine ve Windows'un normal sertifika zinciri hizmetlerine internet erişimi.

Manuel ZIP içindeki Windows EXE dosyalarının kod imzalı olduğu iddia edilmez.

## Kurulum

### Chrome Web Store (Chrome için önerilen)

1. [Hamage Video Downloader’ı](https://chromewebstore.google.com/detail/hamage-video-downloader/achblabecohkjkaonehondnlhalmcgll) Chrome Web Store’dan yükleyin. Geliştirici modu gerekmez.
2. Doğrudan MP4/WebM indirmek için **Kaynak biçimi** seçeneğini kullanın ve Hamage’de özel çıktı klasörü seçmeyin. Chrome, indirmeyi Windows yardımcısı olmadan yapar.
3. Ayrı Windows yardımcısını yalnızca desteklenen şifresiz isteğe bağlı HLS/DASH indirmeleri, ses/görüntü birleştirme, dönüştürme veya Hamage’de özel çıktı klasörü için kurun. Ayrı [Windows Yardımcısı v1.0.1](https://github.com/HMahmut/Hamage-Video-Downloader/releases/tag/v1.0.1) paketini indirin, SHA-256 özetini doğrulayın, ZIP’in tamamını çıkarın ve **Hamage-Kur.exe** dosyasını çalıştırın. Kurucu Chrome Web Store, Edge Add-ons ve geliştirme kimliklerini otomatik kaydeder. Eklentiyi yeniden açıp yardımcı bağlantısını kontrol edin. [Kurulum rehberi](docs/chrome-web-store/NATIVE-SETUP.md).

Microsoft Edge Add-ons başvurusu incelemededir; herkese açık mağaza kaydı yayımlanana kadar Edge için aşağıdaki manuel kurulum seçeneğini kullanabilirsiniz.

### Manuel ZIP (Chrome veya Microsoft Edge)

1. [v1.0.0](https://github.com/HMahmut/Hamage-Video-Downloader/releases/tag/v1.0.0) sayfasından Stable ZIP’i ve eşleşen SHA-256 dosyasını indirin. Çıkarmadan önce özeti doğrulayın.
2. ZIP’in **tamamını** kalıcı bir klasöre çıkarın. İki `_internal` klasörünü ve paketle gelen araçları koruyun.
3. Chrome’da `chrome://extensions`, Edge’de `edge://extensions` sayfasını açın. Geliştirici modunu açıp **Paketlenmemiş öğe yükle** seçeneğiyle çıkarılan **extension** klasörünü seçin.
4. Yukarıdaki yardımcı özelliklerini kullanacaksanız **Hamage-Kur.exe** ile yardımcıyı Windows kullanıcı hesabınıza kaydedin. Hamage’yi yeniden açıp yardımcının bağlı ve FFmpeg’in kullanılabilir olduğunu kontrol edin.

Paketlenmemiş eklenti dosyalarını bu klasörden okur; klasörü silmeyin. Kurulum için tarayıcı veya Windows güvenlik korumalarını kapatmayın.

## Kullanım

Desteklenen video sayfasında videoyu başlatın, Hamage'yi açıp **Videoları tara** düğmesine basın. Yalnız kullanmak istediğiniz gözlenen medya sitelerine izin verin. HLS/DASH için akışı analiz edip kalite/ses seçeneklerini açın; çıktı seçip indirin. İşleri **İndirmeler** ekranından yönetin.

Kaynak biçimindeki MP4/WebM indirmeleri tarayıcı API'sini; HLS/DASH ve dönüştürme yerel yardımcıyı kullanır. Yardımcı her sitenin oturum erişimini sağlayamaz; 401/403 reddini aşmaz. Yeniden deneme için kaynak sekmesini açık tutun.

![Güncellenen indirme yöneticisi sürüm başlığı](docs/screenshots/manager-header.png)

![Mevcut dil ve tema denetimleri](docs/screenshots/settings-dark.png)

Görseller gerçek v1.0 arayüzünü gösterir, kişisel indirme geçmişi içermez. Herkese açık tanıtım küçük resmi: © copyright Blender Foundation | www.sintel.org, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) ([source](https://durian.blender.org/sharing/)). [Görsel notları](docs/SCREENSHOTS.md).

## Güncelleme ve kaldırma

Chrome, mağaza eklentisini Windows yardımcısından bağımsız günceller. Manuel ZIP’i güncellemek için yeni sürümü doğrulayıp ayrı bir klasöre çıkarın ve kullandığınız tarayıcılarda eklentiyi yeni klasörden yükleyin. Yardımcı kullanıyorsanız yeni kurucuyu çalıştırıp bağlantıyı doğrulayın. v1.0.1 yardımcı kurucusu kurulum ve yeniden kurulum sırasında desteklenen eklenti kimliklerini otomatik kaydeder. Manuel ZIP ve yardımcı otomatik güncellenmez.

Eklentiyi yüklü olduğu tarayıcılardan kaldırın. Yardımcıyı kurduysanız ve artık kullanmayacaksanız **Hamage-Kaldir.exe** dosyasını çalıştırın. Native kayıtları kaldırılır; tamamlanan indirmeler, ayarlar ve runtime kopyaları korunur. Verileri elle silmeden [ayrıntılı rehberi](docs/USER-GUIDE.tr.md) okuyun.

## Gizlilik ve bilinen sınırlar

Telemetri sunucusu yoktur. İş/retry adresleri yerel bellekte/oturumda, sınırlı geçmiş ve dosya dizini bu cihazda tutulabilir. Posterler, medya aktarımı ve işletim sisteminin sertifika zinciri hazırlaması ağ bağlantısı kurabilir. Yerel yardımcıya tarayıcı çerezleri/Authorization başlıkları aktarılmaz. Tarayıcı indirmeleri kendi oturum kurallarına tabidir.

İndirme yöneticisi başlığı artık **v1.0 Stable** gösterir; 1.0.0 eklenti manifestiyle uyumludur. Ayrı dağıtılan Windows yardımcısının v1.0.1 sürümü mevcuttur.

Önceki medya ve temiz Windows doğrulamaları korunur. Son TLS düzeltmesiyle beş ardışık internet indirmesi ve güvenilmeyen sertifikanın reddi geçti. Bu, her site/kodek için garanti değildir. [Doğrulama kapsamı](docs/VALIDATION.md).

## Gönüllü destek

Tüm özellikler **ücretsizdir**; ücretli katman, reklam, zorunlu bağış veya ticari kullanım kotası yoktur. Bağış özellik açmaz, öncelikli erişim sağlamaz. Mevcut teknik sınırlar ve güvenlik korumaları geçerlidir.

Geliştirmeye gönüllü destek vermek isterseniz: [Buy Me a Coffee](https://buymeacoffee.com/hamagesf). Bu dış bağlantıyı açmak tamamen isteğe bağlıdır; sağlayıcının koşulları ve gizlilik politikası geçerlidir.

## Kaynak ve lisans

Uygulamanın kendi kaynak kodu **MIT** lisanslıdır. Özel GPL yapılandırmasıyla derlenen **FFmpeg/FFprobe GPL-2.0-or-later** kapsamındadır; MIT bunları yeniden lisanslamaz.

Tam karşılık gelen FFmpeg/bağımlılık kaynak arşivleri, sabitlenmiş tarifler, özetler ve lisans metinleri Stable ZIP'in **ffmpeg-source-build/** klasöründe ikililerle birlikte dağıtılır. [Derleme](docs/BUILDING.md) · [Üçüncü taraf bildirimleri](THIRD-PARTY-NOTICES) · [Kaynak dağıtımı](docs/SOURCE-COMPLIANCE.md).
