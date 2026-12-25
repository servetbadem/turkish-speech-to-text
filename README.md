# SesMetin • Türkçe Speech to Text (STT)

**Türkçe ses ve video kayıtlarını Whisper ile yazıya çevirin.** SesMetin, kendi bilgisayarınızda çalışan bir transkripsiyon uygulamasıdır. Kaydı tarayıcıda dinleyebilir, yanlış tanınan kelimeleri düzeltebilir ve sonucu metin ya da zaman damgalı altyazı olarak indirebilirsiniz.

*Local Turkish speech recognition with faster-whisper, a Turkish web editor, a FastAPI endpoint and a Python CLI. Export transcripts as TXT, JSON, SRT or WebVTT.*

![SesMetin arayüzünde Türkçe bir WAV kaydının düzenlenebilir transkripti](docs/studio.png)

[Kurulum](#kurulum) · [Web arayüzü](#web-arayüzü) · [API](#api) · [Komut satırı](#komut-satırı) · [Kalite ölçümü](#kalite-ölçümü) · [Yol haritası](docs/ROADMAP.md) · [Mimari](docs/ARCHITECTURE.md) · [Sürüm geçmişi](CHANGELOG.md)

## 0.2 ile uzun düzenleme oturumları

- **Sırayı takip edin.** Arayüz dönüşüm aşamasını gösterir. İptal isteği ilk uygun kontrol noktasında uygulanır. Birden fazla sekmeden toplam üç aktif iş gönderebilirsiniz.
- **Kayıt analizi** bölümünde ses seviyesini, tepeye yakın örnek oranını ve kazancı inceleyin. **Kontrol et** düğmesi düşük olasılıklı kelimeler içeren bölümleri süzer. Zaman düğmesinin üzerine geldiğinizde bu kelimeleri görebilirsiniz.
- **Dinleyerek düzeltin.** 0,75× ile 2× arası hız seçin, beş saniye geri sarın. Aranan ifadeyi tüm bölümlerde değiştirebilir, son 30 düzenleme grubunu geri alabilirsiniz. Toplu değiştirme görünür filtreyle sınırlı değildir.
- **Kaldığınız yerden devam edin.** JSON indirip daha sonra **JSON aç** ile yükleyin. Dinlemek için önce aynı sesi seçin, ardından JSON açın. Ses otomatik eşleştirilmez. Dosya sınırı 10 MiB ve 5.000 bölümdür. JSON metni içerir, ses içermez.

## Neler yapabilirsiniz?

| İhtiyaç | Önerilen kullanım |
| --- | --- |
| Ders kaydında bir kavramı bulmak | Kaydı yükleyin, kavramı arayın ve zaman damgasına basarak ilgili bölümü dinleyin. |
| Röportajı yazıya dökmek | Özel adları ipucu olarak girin. Alıntıları kayıtla karşılaştırıp TXT indirin. |
| Türkçe video altyazısı hazırlamak | Videonun ilk ses kanalını çözün. Metni düzenleyip SRT veya WebVTT indirin. |
| Bir uygulamaya STT eklemek | REST API üzerinden JSON alın. Bölüm ve kelime başlangıçlarını saniye cinsinden kullanın. |

Her kayıt en fazla **30 dakika ve 200 MiB** olabilir. Daha uzun kayıtları önceden bölün. Bu sürüm dosya ve tamamlanan mikrofon kaydı işler. Canlı dikte veya konuşmacı ayrımı yapmaz.

## Kurulum

Önerilen ortam 64 bit Python 3.12. Proje klasöründe bir terminal açın. CPU ile başlayabilirsiniz. Model ilk dönüşümde Hugging Face üzerinden indirildiğinden internet ve yeterli disk alanı gerekir. API anahtarı gerekmez.

### Windows

Python kuruluysa **Baslat.cmd** dosyasına çift tıklayın. İlk kurulumdan sonra terminali açık tutup [yerel arayüzü](http://127.0.0.1:8000) açın. Elle kurulum için PowerShell komutları aşağıdadır.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c constraints.txt -e .
.\.venv\Scripts\python.exe -m uvicorn sesmetin.api:app --host 127.0.0.1 --port 8000
```

### Linux ve macOS

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
python -m uvicorn sesmetin.api:app --host 127.0.0.1 --port 8000
```

Uygulamayı durdurmak için terminalde Ctrl+C kullanın. Sonraki örnekler sanal ortamın etkin olduğunu varsayar. PowerShell için `.\.venv\Scripts\Activate.ps1` kullanabilir veya komutların başına `.\.venv\Scripts\` ekleyebilirsiniz. Denenen Windows paket sürümleri [constraints.txt](constraints.txt) içinde yer alır.

### Docker ile CPU kurulumu

```bash
docker build -t sesmetin .
docker run --rm -p 127.0.0.1:8000:8000 -v sesmetin-cache:/home/app/.cache sesmetin
```

Model önbelleği adlandırılmış volume içinde kalır. İlk çalıştırmada modelin indirilmesini bekleyin.

## Web arayüzü

1. [SesMetin’i açın](http://127.0.0.1:8000). WAV, MP3, M4A, WebM veya MP4 seçin. Tarayıcı izin veriyorsa mikrofonla kayıt başlatıp durdurabilirsiniz.
2. **Ses ve tanıma ayarları** altında terim ve yer adlarını girin. Örneğin “Iğdır, Çıldır Gölü, Doğu Ekspresi”. İpucu doğru yazımı garanti etmez.
3. **Metne dönüştür** düğmesine basın. İlk işlem model yükleme süresini de içerir.
4. Zaman düğmesine basıp ilgili kaydı dinleyin. Metin kutularında düzeltme yapın. Arama, Türkçe büyük ve küçük harfleri dikkate alır.
5. Tüm metni kopyalayın veya bir dosya indirin. Arama yalnızca görünümü filtreler. Boş bıraktığınız bölümler dışa aktarılmaz. Düzeltilen bölümün eski kelime zamanları JSON'dan çıkarılır. Bölüm zamanları korunur.

**Çalışmanızı indirin.** Yeni dosya seçmek, yeniden dönüştürmek, temizlemek veya sayfayı kapatmak kaydedilmemiş düzenlemeleri siler. Altyazıları yayımlamadan önce satır uzunluğu ve zamanlamayı kontrol edin.

## API

Kısa istekler için senkron uç, ilerleme ve iptal için [iş kuyruğu ve çalışan Python örneği](docs/ARCHITECTURE.md) kullanılabilir.

| Yöntem | Yol | Sonuç |
| --- | --- | --- |
| POST | /api/v1/jobs | 202 ve iş kimliği |
| GET | /api/v1/jobs/{id}?result=true | Durum, yüzde ve hazırsa sonuç |
| DELETE | /api/v1/jobs/{id} | İptal veya silme |


[Swagger UI](http://127.0.0.1:8000/docs) ve [OpenAPI](http://127.0.0.1:8000/openapi.json) sunucu çalışırken erişilebilir. Durum kontrolü için `GET /health` model, cihaz, yüklenme ve meşguliyet bilgisini verir.

```bash
curl -F "file=@ders.wav" -F "vad=true" -F "normalize=true" -F "prompt=İzmir, Ege Üniversitesi" http://127.0.0.1:8000/api/v1/transcriptions
```

Windows PowerShell'de gerekirse `curl.exe` kullanın. İstek `multipart/form-data` olmalı ve Content-Length içermelidir.

| Alan | Tür | Varsayılan | İşlev |
| --- | --- | --- | --- |
| file | dosya | zorunlu | İlk ses akışı |
| vad | bool | true | Silero ile konuşma bölgelerini algılar |
| normalize | bool | true | Tepe seviyesine göre sınırlı kazanç uygular |
| prompt | metin | boş | 300 karaktere kadar bağlam |

Kısaltılmış örnek yanıt biçimi aşağıdadır. Kelime olasılığı modelin tahminidir.

```json
{
  "language": "tr",
  "model": "base",
  "duration": 1.8,
  "elapsed": 0.9,
  "text": "Merhaba.",
  "segments": [{
    "start": 0.2, "end": 1.3, "text": "Merhaba.",
    "words": [{"start": 0.2, "end": 1.3, "word": "Merhaba.", "probability": 0.94}]
  }]
}
```

Python istemcisi için `pip install httpx` komutunu kullanın.

```python
import httpx

with open("ders.wav", "rb") as audio:
    response = httpx.post(
        "http://127.0.0.1:8000/api/v1/transcriptions",
        files={"file": ("ders.wav", audio)},
        data={"prompt": "İstanbul Teknik Üniversitesi"},
        timeout=1800,
    )
response.raise_for_status()
print(response.json()["text"])
```

| Durum | Anlamı ve yapılacak işlem |
| --- | --- |
| 403 / 411 | Aynı kaynaktan istek gönderin ve gövde uzunluğunu belirtin. |
| 413 / 422 | Boyut, süre, ses kanalı, sessizlik ve form alanlarını kontrol edin. |
| 429 | Bir dönüşüm sürüyor. Tamamlandıktan sonra yeniden deneyin. |
| 503 | Model erişimini, yerel çalışma zamanını ve cihaz ayarını inceleyin. |

## Komut satırı

```bash
sesmetin ders.wav
sesmetin video.mp4 -f srt -o video.srt
sesmetin gorusme.m4a --prompt "Iğdır, Ağrı" -f json -o gorusme.json
sesmetin kayit.wav --no-vad --no-normalize -f vtt -o kayit.vtt
```

Çıktı dosyası zaten varsa komut üzerine yazmaz. PowerShell ile bir klasördeki WAV dosyalarını sırayla dönüştürmek için aşağıdaki döngüyü kullanın. Her CLI çağrısı modeli yeniden açar. Sık isteklerde API daha uygundur.

```powershell
Get-ChildItem .\recordings -Filter *.wav | ForEach-Object {
    sesmetin $_.FullName -o ([IO.Path]::ChangeExtension($_.FullName, ".txt"))
}
```

### Dizinleri tek modelle işleme

Eski kurulumda yeni komutları eklemek için sanal ortamda `python -m pip install -e .` çalıştırın.

```bash
sesmetin-doctor
sesmetin-batch recordings transcripts --recursive -f json > report.jsonl
sesmetin-batch recordings subtitles -f srt --prompt "Kızılırmak, Sivas"
```

Her çağrı bir model kullanır. Alt dizin düzeni korunur. Örneğin ders.wav için ders.wav.json üretilir. Mevcut hedefler atlanır. Modeli veya ayarları değiştirirseniz yeni bir çıktı klasörü seçin. Tamamlanan dosyalar sabit bağlantı (hard link) ile yayımlandığı için NTFS gibi bunu destekleyen bir hedef kullanın. Hatalar sonraki kaydı engellemez. Standart çıktı dosya başına JSON, standart hata akışı toplam sayılardır. En az bir hata varsa çıkış kodu 1 olur. Rapor dosya adları içerebilir.

## Model ve ses işleme

PyAV ilk ses akışını çözer ve tek kanallı 16 kHz PCM üretir. NumPy sabit sinyal kaymasını giderir. İsteğe bağlı normalizasyon kazancı en fazla dört kat artırır. Bu işlem arka plan gürültüsünü de yükseltebilir. Konuşma algılama kapatılabilir. Whisper dil kodu `tr`, görev `transcribe`, beam boyutu 5'tir.

| Ortam değişkeni | Başlangıç | Seçenek |
| --- | --- | --- |
| STT_MODEL | base | tiny, small, medium, large-v3 veya uyumlu yerel CTranslate2 model dizini |
| STT_DEVICE | cpu | Uyumlu NVIDIA ortamında cuda |
| STT_COMPUTE | int8 | CUDA seçilince varsayılan float16 |
| STT_OFFLINE | 0 | 1 ile yalnızca yerel model dosyaları |

Türkçe için çok dilli model seçin. İngilizceye özel `.en` modellerinden kaçının. Modeli ilk kez çevrimiçi çalıştırdıktan sonra PowerShell'de `$env:STT_OFFLINE="1"` veya Bash'te `export STT_OFFLINE=1` ayarlayıp sunucuyu yeniden başlatın. Daha büyük bir modeli karşılaştırmak için önce çevrimiçi modda `STT_MODEL=small` seçin. GPU kurulumu için [faster-whisper](https://github.com/SYSTRAN/faster-whisper) projesinin uyumluluk bilgilerini kontrol edin.

## Gizlilik ve kullanım sınırları

- Yerel kurulumda ses tarayıcıdan kendi bilgisayarınızdaki sunucuya gider. Uygulama bir transkript arşivi tutmaz. HTTP yüklemesi sırasında geçici dosya kullanılabilir. İndirmeler, pano ve model önbelleği kullanıcı denetimindedir.
- Yalnızca işlemeye yetkili olduğunuz kayıtları kullanın. Tanıma modeli olmayan sözler ekleyebilir veya sözcük atlayabilir. Alıntı, rakam ve özel adları kaynakla karşılaştırın.
- Tek sunucu süreci bir defada bir dönüşüm yapar. Çoklu worker kullanımı model belleğini çoğaltır. Uygulamada kullanıcı doğrulama yoktur. Yerel adresle sınırlı tutun. Genel ağ hizmeti için [planda](PLAN.md) belirtilen ek kontroller gerekir.

## Kalite ölçümü

```bash
python -m pip install -e ".[dev,metrics]"
python -m pip check
python -m ruff check src tests scripts
python -m pytest -q
sesmetin ornek.wav -o tahmin.txt
python scripts/evaluate.py referans.txt tahmin.txt
```

UTF-8 referans ve tahmin metinlerinde Türkçe İ/ı dönüşümü uygulanır, noktalama ayrılır ve boşluklar sadeleştirilir. WER kelime, CER karakter düzeyinde ekleme, silme ve değiştirme sayısının referans uzunluğuna oranıdır. CER boşlukları içerir. Düşük değer daha iyidir. İşlem süresini ses süresine bölerek gerçek zaman faktörünü karşılaştırabilirsiniz.

Yerel denemede Microsoft Tolga ile üretilen 6,348 saniyelik tek bir örnekte base CPU int8 modeli “Merhaba, bugün Türkçe konuşmayı yazıya dönüştürüyoruz. İstanbul çok güzel bir şehir.” metnini iki cümle arasında virgül kullanarak tanıdı. Normalizasyon sonrası WER ve CER %0 oldu. Bu örnek yalnızca işlev kontrolüdür. Doğal konuşma, farklı ağızlar, uzaktan mikrofon ve üst üste konuşmalar için genellenemez.

İsteğe bağlı editör testi için Chrome kurulu ve sunucu 8000 portunda çalışırken ayrı terminalde `python -m pip install playwright` ve `python scripts/check_editor.py` çalıştırın. Bu test ses yüklemeden JSON açmayı, filtreleri, toplu düzeltmeyi, geri almayı, indirmeyi ve dar ekranı denetler.

## Sorun giderme

- **DLL yüklenemiyor.** Windows x64 ortamında proje bağımlılıklarını yeniden kurun. Gerekirse Microsoft Visual C++ Redistributable x64 kurulumunu kontrol edin.
- **Model indirilemiyor.** İlk çalıştırmada çevrimdışı ayarını kapatın. Bağlantıyı ve boş alanı kontrol edin. Hazır bir yerel model dizini de seçebilirsiniz.
- **Bazı kelimeler yok.** Konuşma filtresini kapatıp tekrar deneyin. Sessiz kayıtları yakından kontrol edin.
- **Video tarayıcıda oynatılamıyor.** Tarayıcı ve PyAV farklı biçimleri destekleyebilir. Dinleyerek düzenleme için WAV deneyin.
- **Mikrofon izni yok.** Yerel adresi açın, site iznini ve işletim sistemi mikrofon ayarını kontrol edin.

## Proje düzeni

```text
src/sesmetin/
  audio.py           Ses çözme ve ön işleme
  transcription.py   Model yaşam döngüsü ve Türkçe çıkarım
  api.py             Senkron ve kuyruklu HTTP uçları
  jobs.py            FIFO, iptal ve süre sonu
  batch.py           Dizin tabanlı dönüşüm
  doctor.py          Yerel bağımlılık denetimi
  cli.py             Komut satırı
  export.py          CLI metin ve altyazı biçimleri
  web/               HTML, CSS ve tarayıcı düzenleyicisi
scripts/evaluate.py  WER ve CER ölçümü
tests/               Model indirmeyen testler
docs/                Tanıtım sayfası ve yayın rehberi
.github/workflows/   Windows ve Linux test iş akışı
```

[Katkı rehberi](CONTRIBUTING.md) · [Yayın ve SEO kontrol listesi](docs/PUBLISHING.md) · [MIT lisansı](LICENSE)

SesMetin kodu MIT lisanslıdır. [Whisper](https://github.com/openai/whisper), [faster-whisper](https://github.com/SYSTRAN/faster-whisper), [PyAV](https://github.com/PyAV-Org/PyAV) ve kullanılan model dosyalarının kendi lisansları geçerlidir.
