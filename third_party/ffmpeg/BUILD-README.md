# Hamage minimal FFmpeg — Windows x64 kaynak derlemesi

1 Aralık 2026. Bu klasör özel FFmpeg/FFprobe derlemesinin kaynaklarını, kilitlerini ve tarifini içerir. Uygulama arayüzünü veya indirme motorunu yeniden tasarlamaz.

## İşlevden bileşene

Python yardımcı HTTP(S) aktarımını, erişim kontrolünü, DASH XML ayrıştırmasını, HLS ana/medya listelerini ve parça sıralamasını yapar. FFmpeg'e yalnız uygulamanın yerel çalışma alanındaki dosyalar verilir. Bu nedenle FFmpeg içinde HTTP/TLS, MPD/libxml2, FTP, RTMP, capture, ekran, font ve altyazı çizim desteği gerekmez.

| Mevcut işlev | Tutulan bileşen |
|---|---|
| MP4/fMP4, WebM/Matroska, HLS-TS/fMP4; DASH init+parça girdileri | mov, matroska, hls, mpegts demuxer; file protokolü |
| Ses girdilerinin mevcut uyumluluğu | aac, mp3, wav, ogg, flac, ac3, eac3 demuxer |
| MP4/WebM yeniden kodlamasız kaydetme | mov/mp4/ipod, matroska/webm muxer; native bitstream filtreleri ve ayrıştırıcılar |
| MP4'e gerektiğinde dönüşüm | libx264, yerleşik AAC |
| WebM'e gerektiğinde dönüşüm | libvpx VP9 (10 bit dahil), libopus |
| MP3, M4A, WAV | libmp3lame, AAC veya copy, PCM S16LE; mp3/ipod/wav muxer |
| Metadata ve çıktı doğrulama | ffprobe, mevcut native decoder'lar, AV1 için dav1d |
| Ses/renk biçimi uyarlama | swresample/swscale ve sınırlandırılmış filter listesi |
| Matroska sıkıştırılmış başlıkları / native codec yolları | zlib 1.4 ve bzip2 1.0.8 |
| Tam ses/görüntü çözme ile test | null muxer, wrapped_avframe encoder |

Native decoder/parser/bitstream filtreleri mevcut kapsayıcılardaki codec uyumluluğunu korumak için geniş tutulmuştur. Bu, mümkün olan en küçük EXE iddiası değildir. Minimizasyon esas olarak dış kütüphaneler, protokoller, demuxer/muxer ve encoder yüzeyindedir. HLS ana listesi ve DASH seçenekleri Python'da işlenir; FFmpeg'in libxml2 olmaması DASH özelliğini kaldırmaz. Şifreli HLS ve ContentProtection taşıyan DASH yine reddedilir.

## Kaynak ve araç zinciri

`source-lock.json` sekiz kaynak arşivinin tam commit/sürüm, resmi URL, lisans ve SHA-256 değerlerini içerir. Arşivler `sources/` içindedir; uygulanan kaynak yaması yoktur. Yayıncı tarafından yayımlanan özetler mevcutsa ayrıca eşleştirilmiştir. GitHub codeload içerikleri tam commit ve yerel SHA ile sabittir; yerel özet tek başına yayıncı imzası değildir.

`toolchain-lock.json` MSYS2 tabanının SHA'sını, bütün 125 kurulu build paketini, sonradan kullanılan 49 paket arşivini ve imza özetlerini kilitler. GCC/MinGW CRT statik çalışma zamanı girdileri codec bağımlılığıyla karıştırılmaz; gerçek link girdileri `tools-manifest.json` ve linker map dosyalarındadır. Araç zincirinin Python/OpenSSL vb. derleme bağımlılıkları uygulamaya kopyalanmaz. Windows sistem DLL'leri platform bağımlılığıdır ve bu tarifle derlenmez.

## Yeniden derleme

Temiz Windows x64 üzerinde, `C:\HamageFFBuild` bulunmuyorken bu klasörde `powershell -ExecutionPolicy Bypass -File .\Rebuild-Minimal.ps1` çalıştırılır. Yönetici izni, Docker veya host PATH değişikliği gerektirmez. Resmi MSYS2 tabanı ve kilitlenmiş imzalı paketler indirilir; paket envanteri değişirse işlem durur. Kaynaklar özetleri doğrulanarak açılır. Sabit build yolu, kaynak tarihi, locale, dosya yolu eşlemesi ve PE timestamp kapatma seçenekleri tarifte kayıtlıdır. Derleme iki iş ve düşük işlem önceliğiyle çalışır.

Başka bir tam temiz derlemenin aynı baytları ürettiği henüz kanıtlanmış değildir. Tarif/ortam sabitlenmesi ile bağımsız bit düzeyi yeniden üretilebilirlik aynı iddia değildir. Yeniden derleme sonunda `tools-manifest.json` ile hash karşılaştırılır; fark varsa başarı sayılmaz, loglar incelenir. Sabit root önceden varsa betik onu silmez. İlerlemeyi kaybetmemek için çalışan hash adlı betik değiştirilmez.

## Lisans ve güvenlik sınırı

Bu FFmpeg profili GPL-2.0-or-later'dır; nonfree veya version3 seçeneği istenmez. İlgili kaynakların tamamı, build betikleri, FFmpeg GPL/LGPL ve kütüphane lisans metinleri birlikte verilmelidir. Statik runtime'ların GCC Runtime Library Exception ve MinGW izin metinleri `toolchain-license-notices/` içindedir. Ticari codec patent hakkı veya hukuki uygunluk garantisi verilmez.

OSV tam commit sorguları ve NVD sürüm sorguları kayıtlıdır. Boş sonuç tüm güvenlik açıklarının bulunmadığını kanıtlamaz. Yerel dosya protokolü saldırgan medya ayrıştırıcısındaki bellek hatalarını ortadan kaldırmaz. Güncellemeler kaynak kilidi ve etkilenen testlerle yönetilmelidir.
