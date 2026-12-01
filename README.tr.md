# Hamage Video Downloader

**Windows üzerinde Chrome ve Microsoft Edge için** yerel video indirme yardımcısı.

[English](README.md) · [Kullanım rehberi](docs/USER-GUIDE.tr.md) · [Gizlilik](PRIVACY.md) · [Güvenlik](SECURITY.md)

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

Eklenti şu anda **paketlenmemiş** olarak yüklenir; Chrome Web Store/Edge Add-ons yayını değildir. EXE dosyalarının kod imzalı olduğu iddia edilmez.

## Kurulum

1. Bu deponun **Releases** bölümünde **v1.0.0** sürümünü açın.
2. Stable ZIP ve eşleşen SHA-256 dosyasını indirin; özeti doğrulayın.
3. ZIP'in **tamamını** kalıcı bir klasöre çıkarın. İki _internal klasörünü ve araçları koruyun.
4. **Hamage-Kur.exe** ile yerel yardımcıyı kullanıcı hesabınıza kaydedin.
5. Chrome'da chrome://extensions, Edge'de edge://extensions sayfasını açın. Geliştirici modu → **Paketlenmemiş öğe yükle** ile çıkarılan **extension** klasörünü seçin.
6. İki tarayıcıda da Hamage'yi açıp yerel yardımcının bağlı, FFmpeg'in kullanılabilir olduğunu kontrol edin.

Paketlenmemiş eklenti dosyalarını bu klasörden okur; klasörü silmeyin. Kurulum için tarayıcı/Windows güvenlik korumalarını kapatmayın.

## Kullanım

Desteklenen video sayfasında videoyu başlatın, Hamage'yi açıp **Videoları tara** düğmesine basın. Yalnız kullanmak istediğiniz gözlenen medya sitelerine izin verin. HLS/DASH için akışı analiz edip kalite/ses seçeneklerini açın; çıktı seçip indirin. İşleri **İndirmeler** ekranından yönetin.

Kaynak biçimindeki MP4/WebM indirmeleri tarayıcı API'sini; HLS/DASH ve dönüştürme yerel yardımcıyı kullanır. Yardımcı her sitenin oturum erişimini sağlayamaz; 401/403 reddini aşmaz. Yeniden deneme için kaynak sekmesini açık tutun.

![Güncellenen indirme yöneticisi sürüm başlığı](docs/screenshots/manager-header.png)

![Mevcut dil ve tema denetimleri](docs/screenshots/settings-dark.png)

Görseller gerçek v1.0 arayüzünü gösterir, kişisel indirme geçmişi içermez. Herkese açık tanıtım küçük resmi: © copyright Blender Foundation | www.sintel.org, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/) ([source](https://durian.blender.org/sharing/)). [Görsel notları](docs/SCREENSHOTS.md).

## Güncelleme ve kaldırma

Yeni sürümü ayrı klasöre çıkarıp doğrulayın, kurucusunu çalıştırın ve iki tarayıcıdaki eklentiyi yeni klasörden yükleyin/yenileyin. Eski klasörü kaldırmadan yeni bağlantıyı doğrulayın. Otomatik güncelleyici yoktur.

İki tarayıcıdan eklentiyi kaldırıp **Hamage-Kaldir.exe** çalıştırın. Native kayıtları kaldırılır; tamamlanan indirmeler, ayarlar ve runtime kopyaları korunur. Verileri elle silmeden [ayrıntılı rehberi](docs/USER-GUIDE.tr.md) okuyun.

## Gizlilik ve bilinen sınırlar

Telemetri sunucusu yoktur. İş/retry adresleri yerel bellekte/oturumda, sınırlı geçmiş ve dosya dizini bu cihazda tutulabilir. Posterler, medya aktarımı ve işletim sisteminin sertifika zinciri hazırlaması ağ bağlantısı kurabilir. Yerel yardımcıya tarayıcı çerezleri/Authorization başlıkları aktarılmaz. Tarayıcı indirmeleri kendi oturum kurallarına tabidir.

İndirme yöneticisi başlığı artık **v1.0 Stable** gösterir; 1.0.0 manifesti ve yerel yardımcıyla uyumludur.

Önceki medya ve temiz Windows doğrulamaları korunur. Son TLS düzeltmesiyle beş ardışık internet indirmesi ve güvenilmeyen sertifikanın reddi geçti. Bu, her site/kodek için garanti değildir. [Doğrulama kapsamı](docs/VALIDATION.md).

## Gönüllü destek

Tüm özellikler **ücretsizdir**; ücretli katman, reklam, zorunlu bağış veya ticari kullanım kotası yoktur. Bağış özellik açmaz, öncelikli erişim sağlamaz. Mevcut teknik sınırlar ve güvenlik korumaları geçerlidir.

Geliştirmeye gönüllü destek vermek isterseniz: [Buy Me a Coffee](https://buymeacoffee.com/hamagesf). Bu dış bağlantıyı açmak tamamen isteğe bağlıdır; sağlayıcının koşulları ve gizlilik politikası geçerlidir.

## Kaynak ve lisans

Uygulamanın kendi kaynak kodu **MIT** lisanslıdır. Özel GPL yapılandırmasıyla derlenen **FFmpeg/FFprobe GPL-2.0-or-later** kapsamındadır; MIT bunları yeniden lisanslamaz.

Tam karşılık gelen FFmpeg/bağımlılık kaynak arşivleri, sabitlenmiş tarifler, özetler ve lisans metinleri Stable ZIP'in **ffmpeg-source-build/** klasöründe ikililerle birlikte dağıtılır. [Derleme](docs/BUILDING.md) · [Üçüncü taraf bildirimleri](THIRD-PARTY-NOTICES) · [Kaynak dağıtımı](docs/SOURCE-COMPLIANCE.md).
