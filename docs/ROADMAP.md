# SesMetin 0.2 • Tek kayıttan günlük çalışma ortamına

## Kullanıcı hikâyeleri ve kabul ölçütleri

1. Bir araştırmacı dönüşümü başlatıp ilerlemeyi görmek ve yanlış dosyayı iptal etmek istiyor. Mevcut senkron API korunacak. Yeni iş API'sinde sıraya alma, aşama ve zaman tabanlı ilerleme, sonuç alma, silme olacak. En fazla üç aktif iş, tek model kilidi, on beş dakika sonuç ömrü ve kapatmada temizlik. Hatalı iş sonraki işi durdurmamalı.
2. İçerik üreticisi dinlerken hatalı isimleri bulmak istiyor. Düşük kelime olasılıklarını işaretle, oynatılan bölümü vurgula, hız ve geri sarma ekle. Türkçe arama, tüm eşleşmeleri düzeltme ve geri alma birlikte çalışmalı. Kullanıcı düzenlemeleri kaybetmeden önce uyarı almalı.
3. Öğrenci kaldığı yerden devam etmek istiyor. Ses saklamadan JSON içe aktarımı, yapı ve boyut kontrolü, isteğe bağlı ses eşleştirme. Dosya adı ve metinler HTML olarak yorumlanmamalı. İndirme arama filtresinden bağımsız olmalı.
4. Arşivci bir dizini tek modelle işlemeli. Aynı isimde farklı uzantılar çakışmamalı. Hata sonrası devam, mevcut çıktıları atlama, yarım çıktılardan korunma ve sonuç raporu. Kurulum sorunu yaşayanlar için model indirmeyen tanılama.
5. Bakım ve kalite. Kuyruk geçişleri, iptal, süre sonu, toplu işlem ve düzenleyici için regresyon testleri. Gerçek Whisper ile çevrimdışı kontrol, tarayıcı ve dar ekran denemesi. Mimari, veri ömrü, komutlar, sürüm notları ve görselleri güncelle.

## Sonraki sürümler için karar noktaları

- 0.3 • Uzun kayıtlar. Disk kotası, çökme sonrası kurtarma, örtüşen parçalarda tekrar temizleme ve iki saatlik gerçek kayıtta zaman kayması ölçümü. Kalıcı saklama açık rızaya bağlı olmalı.
- 0.4 • Konuşmacı ayrımı. İzinli çok konuşmacılı veri, model lisansı, örtüşen ses testi, elle etiket düzeltme ve DER ölçümü. Kimlik tahmini yapma.
- 0.5 • Canlı altyazı. WebSocket geri basıncı, geçici ve kesin metin ayrımı, bağlantı kurtarma, p95 gecikme ölçümü ve klavye erişimi.
- Araştırma • Aksan, yaş, mikrofon, gürültü ve özel isim gruplarına göre WER, CER, RTF ve bellek tablosu. Kullanıcı izni alınmış kayıtlar ve karşılaştırılabilir donanım olmadan başarı oranı yayımlama.
- Ağ sürümü • Kullanıcı başına yetkilendirme ve kota, izole çözücü, TLS, veri silme denetimi ve yük testleri tamamlanmadan servisi genel ağa açma.
