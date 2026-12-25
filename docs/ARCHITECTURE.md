# İşleme mimarisi ve veri ömrü

```mermaid
flowchart LR
    UI[Web editörü] --> Jobs[İş API'si]
    Jobs --> FIFO[Geçici dosya ve FIFO]
    FIFO --> Lock[Tek model kilidi]
    Sync[Senkron API] --> Lock
    Lock --> Audio[PyAV ve NumPy]
    CLI[CLI veya toplu işlem] --> Audio
    Audio --> Engine[Whisper ve Silero]
    Engine --> Result[Metin ve zamanlar]
    Result --> UI
    Result --> Export[TXT / JSON / SRT / VTT]
```

## API yaşam döngüsü

1. POST /api/v1/jobs için senkron API ile aynı multipart alanlarını gönder. HTTP 202 yanıtındaki id değerini sakla. Dosya işleminin tamamlanması beklenmeden yanıt döner. Yüklemenin kendisi tamamlanmış olmalıdır.
2. GET /api/v1/jobs/{id} ile izle. Durum queued, decoding, loading, transcribing ve completed sırasını izler. Hata durumunda failed ve error döner. İlerleme, son segmentin bitiş zamanına dayanır. Yüzde bir süre tahmini değildir.
3. GET /api/v1/jobs/{id}?result=true ile sonucu al. Dönüşüm bitene kadar result null'dır.
4. DELETE /api/v1/jobs/{id} ile sonucu bırak veya işi iptal et. Bekleyen iş kuyruktan çıkar. Çalışan işte erişim hemen kapanır. Model yükleme ve çıkarım gibi bölünemeyen işlemler bir sonraki kontrol noktasına kadar sürebilir. Silinen kimlik için 404 döner.

```python
import time
import httpx

with httpx.Client(base_url="http://127.0.0.1:8000", timeout=120) as client:
    with open("ders.wav", "rb") as f:
        job = client.post("/api/v1/jobs", files={"file": f}).raise_for_status().json()
    path = "/api/v1/jobs/" + job["id"]
    try:
        while True:
            state = client.get(path, params={"result": True}).raise_for_status().json()
            if state["state"] == "failed":
                raise RuntimeError(state["error"])
            if state["state"] == "completed":
                print(state["result"]["text"])
                break
            time.sleep(1)
    finally:
        client.delete(path)
```

## Kapasite ve gizlilik

| Veri | Konum | Ömür |
| --- | --- | --- |
| Yükleme | HTTP geçici dosyası | İstek süresi |
| Kuyruk girdisi | İşletim sistemi geçici dosyası | İş bitene veya iptal uygulanana kadar |
| Tamamlanmış iş | Süreç belleği | Silininceye kadar, en fazla yaklaşık 15 dakika |
| Metin ve geri alma | Tarayıcı belleği | Oturum veya temizleme |
| Dışa aktarma | Kullanıcının seçtiği disk | Kullanıcı silene kadar |

Tek Uvicorn worker kullan. Üç aktif kuyruk işi ve tamamlananlar dahil 32 kayıt sınırı var. Dolu kuyrukta 429, geçici dosya hatasında 507 döner. Aktif kuyruk sınırı, multipart ayrıştırması öncesindeki ham bağlantı sayısını sınırlamaz. Aynı süreçte senkron uç ve kuyruk modeli paylaşır. CLI ayrı süreçtir. Sunucu yeniden başladığında kuyruk ve sonuçlar kaybolur.

İş kimliği sonuç erişimi sağlar. URL içeren erişim günlüklerini paylaşma. Gerekirse Uvicorn'u --no-access-log ile başlat. Web arayüzü sonuç alındıktan sonra silme isteği yollar. Sekmenin beklenmedik kapanması halinde süre aşımı geçerlidir. Kimlik doğrulama eklenmeden ortak sunucuda kullanma.

## Kalite ve ölçüm

Mono 16 kHz sinyalde, kazanç uygulanmadan önce DC çıkarılmış RMS seviyesi dBFS cinsinden ölçülür. Tam ölçeğe yakın örnek yüzdesi DC çıkarılmadan önce mutlak genliği en az 0,999 olan örneklerden hesaplanır. Editör -40 dBFS altında düşük seviye, %0,1 ve üzerinde olası kırpılma uyarısı verir. Sessiz aralar RMS'i düşürür. Bu eşikler tanı koymaz ve gürültü ölçümü yerine geçmez.

Editör bir kelime olasılığı 0,65 altına inince bölümü işaretler. Değerler kalibre edilmiş doğruluk yüzdesi değildir. Düzenleme sonrası kelime hizası geçersizleştiğinden ilgili bölümde bu işaretler kalkar.
