# Kurulum, kullanım, güncelleme ve kaldırma

## Özeti doğrulayın

Aynı sürümün SHA-256 dosyasını kullanın:

    $expected = (Get-Content .\Hamage-Video-Downloader-v1.0-Stable.zip.sha256).Split(' ')[0]
    $actual = (Get-FileHash .\Hamage-Video-Downloader-v1.0-Stable.zip -Algorithm SHA256).Hash
    if ($actual -ne $expected) { throw 'Checksum mismatch' }

Dosya özeti bozulmayı tespit eder; kod imzası değildir.

## Kurulum

Tüm dosyaları kalıcı bir klasöre çıkarın. Hamage-Kur.exe çalıştırın. Chrome ve Edge'in eklenti yönetiminde Paketlenmemiş öğe yükle ile extension klasörünü seçin. Yerel yardımcı kurulumu, tarayıcı eklentisini kendiliğinden yüklemez.

Native kayıtlar kullanıcı hesabına ve iki tarayıcıya yapılır. Yardımcı runtime ve araçlarını kendi sürümlü klasörüne kopyalar. **%LOCALAPPDATA%\HamageVideoDownloader-v0.4** adı uyumluluk için korunmuştur; çalışan sürümün eski olduğu anlamına gelmez.

## İndirme

1. Normal, desteklenen sayfada videoyu başlatın.
2. Hamage'yi açıp tarayın; yalnız gerekli, gözlenen medya sitelerine izin verin.
3. HLS/DASH için akışı analiz edip mevcut kalite/ses seçeneğini seçin.
4. Kaynak biçimini veya çıktı biçimini seçip İndir'e basın.
5. İndirmeler ekranından kuyruk, iptal, yeniden deneme ve klasör açmayı kullanın.

Kaynak MP4/WebM tarayıcıdan iner; dönüştürme/HLS/DASH için yardımcı gerekir. Birleştirme/kodlamada hız ve ETA bulunmayabilir. Boyut/süre tahmin edilmez. Yeniden deneme için kaynak sekmesi ve geçerli erişim gerekir; imzalı adresler sona erebilir.

## Güncelleme

Yeni sürümü ayrı çıkarıp doğrulayın. Kurucuyu çalıştırıp iki tarayıcıda yeni extension klasörünü seçin. Eski klasörü kaldırmadan yeni bağlantıyı doğrulayın. Ayarlar ve tamamlanan dosyalar korunur. Tek EXE'yi diğer dosyalardan ayırıp kopyalamayın.

## Kaldırma

Hamage'yi iki tarayıcıdan kaldırıp Hamage-Kaldir.exe çalıştırın. Bu işlem native kayıtları kaldırır; videoları, ayarları ve tüm runtime kopyalarını silmez. Süreçleri kapatıp gerekli yedeği aldıktan sonra uygulama ve yardımcı veri klasörünü elle kaldırabilirsiniz. Uygulamayı kaldırmak için indirme klasörünüzü silmeyin.

## Sorun giderme

- Yardımcı bağlı değilse tam paketin kurucusunu çalıştırıp eklentiyi yeniden açın.
- FFmpeg eksikse doğrulanmış paketi tamamen geri yükleyin; paket PATH'teki rastgele bir araca dönmez.
- Ağ/sertifika hatasında bağlantıyı ve Windows'un normal zincir hizmetlerini kontrol edin; güvenlik denetimini kapatmayın.
- Erişim reddinde yetkili sayfadan yeniden tarayın. Yardımcı çerez/Authorization aktarmaz, 401/403 aşmaz.
- Sonuç yoksa videoyu oynatıp tarayın ve site erişimini kontrol edin. DRM, şifreli/canlı akış ve YouTube desteklenmez.
