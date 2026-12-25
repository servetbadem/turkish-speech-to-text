# Türkçe Speech to Text • Uygulama planı

Amaç, öğrencinin ders kaydını, gazetecinin izinli röportajını ve içerik üreticisinin videosunu kendi bilgisayarında aranabilir metne ve altyazıya dönüştürmesi. Öncelikler gizlilik, Türkçe doğruluğu, erişilebilirlik ve kolay kurulum.

## Sıralı teslim adımları

1. **Temel ve tekrarlanabilir kurulum** — Python 3.12, src düzeni, ayrı ses, çıkarım, dışa aktarım, HTTP ve web katmanları. Git dışında kalan sanal ortam ve model önbelleği. CPU temel profil. Kabul ölçütü temiz kurulum ve bağımlılık kontrolü.
2. **Ses hattı** — Yükleme boyutu ve çözülen süreyi sınırla. PyAV ile ilk ses akışını çöz, mono 16 kHz PCM'e çevir, DC kaymasını gider, isteğe bağlı sınırlı kazanç uygula. Sessiz, bozuk ve aşırı uzun girdiler için anlaşılır hatalar. Zaman çizgisini koru.
3. **Whisper** — faster-whisper, sabit tr, isteğe bağlı VAD ve terim ipucu, kelime ve bölüm zamanları. Modeli bir kez yükle. Aynı anda tek iş, yoğunlukta hızlı geri bildirim. TXT, JSON, SRT ve WebVTT için ortak veri modeli.
4. **API ve komut satırı** — Sürümlü multipart uç noktası, durum kontrolü, OpenAPI, makinece okunabilir hatalar. Toplu işlem için betiklenebilir yerel komut. Kalıcı sunucu arşivi oluşturma.
5. **Web stüdyosu** — Mobil uyumlu Türkçe arayüz, sürükle bırak, mikrofon, oynatma, zaman damgasına gitme, arama, düzeltme, kopyalama ve indirme. Klavye erişimi, canlı durum mesajları, açık izin ve silme denetimleri.
6. **Doğrulama** — Sentetik sesle örnekleme, sessizlik, sınır, hata ve altyazı testleri. Model indirmeden HTTP sözleşmesi testi. Gerçek modelle uçtan uca deneme, tarayıcı kontrolü, CI. Türkçe referans metinden WER ve CER ölçümü. Denenmeyen koşulları kaydet.
7. **Dağıtım ve keşfedilebilirlik** — Yerel çalıştırma ve Docker, kullanım senaryoları, API örnekleri, sorun giderme, kaynak ve gizlilik sınırları, katkı rehberi, lisans. Türkçe ve İngilizce arama niyetlerine uygun README, dizine eklenebilir statik tanıtım sayfası, GitHub açıklaması ve konu etiketleri. Yayın sonrası Search Console kontrol listesi. Sıralama garantisi verilmez.

## Riskler ve sonraki sürümler

- VAD kısa sözleri atlayabilir. Devre dışı bırakma ve kullanıcı incelemesi sun. Özel isimler, sayılar ve aksanlar için izinli test kümesi oluştur. Model seçiminde WER, CER, gerçek zaman faktörü ve tepe bellek karşılaştır.
- Yerel sürüm güvenilen kullanıcıya yönelik. İnternete açılmadan önce kimlik doğrulama, kota, izole medya işçisi, TLS ve saklama politikası gerekecek.
- Uzun kayıtlar için disk tabanlı sıra, iptal ve kaldığı yerden devam. Ardından konuşmacı ayrımı, canlı akış ve ekran okuyucu kullanıcılarıyla kullanılabilirlik araştırması. Bu özellikler ek veri ve kaynak gerektirdiğinden ayrı sürümlerde değerlendirilecek.

## Uygulama kaydı

1–5. Python paketi, ses hattı, Whisper, CLI, REST API ve web düzenleyici tamamlandı.
6. Windows Python 3.12 temiz ortamında 9 test geçti. CPU base modeli çevrimdışı denendi. Chrome ile dosya yükleme, metin düzenleme, SRT indirme, temizleme ve 375 piksel genişlik kontrol edildi. Gerçek mikrofon, CUDA, Docker, Linux ve uzak CI çalıştırılmadı.
7. README, proje görseli, Dockerfile, GitHub Actions ve Pages kaynakları hazırlandı. Uzak depo, yayın ve dizin işlemleri yapılmadı.
