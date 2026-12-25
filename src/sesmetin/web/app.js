const $ = id => document.getElementById(id),
    audio = document.querySelector("audio")
let source, data, recorder, timer
const statusText = t => $("status").textContent = t
for (let n = 0; n < 41; n++) {
    const bar = document.createElement("i");
    bar.style.height = 8 + Math.sin(n * .61) ** 2 * (60 - Math.abs(n - 20) * 2.7) + "px";
    $("wave").append(bar)
}
fetch("/health").then(r => r.json()).then(h => $("health").textContent = "● Whisper " + h.model + " · " + h.device.toUpperCase()).catch(() => $("health").textContent = "Bağlantı yok")

function lock(b) {
    for (const id of ["drop", "record", "clear", "file", "normalize", "vad", "prompt"]) $(id).disabled = b
    $("run").disabled = b || !source
}

function reset() {
    data = null;
    $("segments").replaceChildren();
    $("result").hidden = true;
    $("empty").hidden = false;
    $("search").value = ""
}

function select(file) {
    if (file && file.size > 200 * 1024 ** 2) return statusText("200 MiB'dan küçük bir dosya seç.")
    reset();
    source = file;
    $("file").value = "";
    $("name").textContent = file?.name || "Dosya seç veya buraya bırak"
    if (audio.src) URL.revokeObjectURL(audio.src)
    audio.removeAttribute("src");
    audio.hidden = !file
    if (file) audio.src = URL.createObjectURL(file)
    audio.load();
    statusText("");
    lock(false)
}
$("clear").onclick = () => {
    select(null);
    $("prompt").value = ""
}
$("drop").onclick = () => $("file").click()
$("file").onchange = e => {
    if (e.target.files.length) select(e.target.files[0])
}
window.ondragover = e => e.preventDefault()
window.ondrop = e => {
    e.preventDefault();
    if (!$("drop").disabled && e.dataTransfer.files.length) select(e.dataTransfer.files[0])
}
$("record").onclick = async () => {
    if (recorder?.state === "recording") {
        recorder.stop();
        return
    }
    let stream
    try {
        lock(true);
        audio.pause()
        stream = await navigator.mediaDevices.getUserMedia({
            audio: true
        })
        const chunks = []
        recorder = new MediaRecorder(stream)
        recorder.ondataavailable = e => chunks.push(e.data)
        recorder.onstop = () => {
            clearInterval(timer);
            stream.getTracks().forEach(t => t.stop())
            $("record").textContent = "● Mikrofonla kaydet";
            lock(false)
            select(new File(chunks, recorder.mimeType.includes("mp4") ? "kayit.mp4" : "kayit.webm", {
                type: recorder.mimeType
            }))
        }
        recorder.start(1000);
        $("record").disabled = false
        let t = 0;
        $("record").textContent = "■ Kaydı durdur"
        timer = setInterval(() => {
            $("record").textContent = "■ Kaydı durdur · " + (++t) + " sn";
            if (t >= 1799 && recorder.state === "recording") recorder.stop()
        }, 1000)
    } catch {
        stream?.getTracks().forEach(t => t.stop());
        lock(false);
        statusText("Mikrofon açılamadı. İzinleri ve localhost veya HTTPS bağlantısını kontrol et.")
    }
}

function stamp(t, sep = ".") {
    const ms = Math.round(t * 1000)
    return [Math.floor(ms / 3600000), Math.floor(ms / 60000) % 60, Math.floor(ms / 1000) % 60].map(x => String(x).padStart(2, "0")).join(":") + sep + String(ms % 1000).padStart(3, "0")
}

function show() {
    $("result").hidden = false;
    $("empty").hidden = true
    $("info").textContent = data.duration + " sn ses · " + data.elapsed + " sn işlem · " + data.segments.length + " bölüm"
    for (const s of data.segments) {
        const row = document.createElement("div"),
            btn = document.createElement("button"),
            area = document.createElement("textarea")
        row.className = "cue";
        btn.textContent = stamp(s.start).slice(0, 8)
        btn.onclick = () => {
            audio.currentTime = s.start;
            audio.play().catch(() => statusText("Tarayıcı bu ses biçimini oynatamıyor."))
        }
        area.value = s.text;
        area.setAttribute("aria-label", btn.textContent + " bölümü")
        area.oninput = () => {
            s.text = area.value;
            delete s.words
        }
        row.append(btn, area);
        $("segments").append(row)
    }
}
$("run").onclick = async () => {
    lock(true);
    reset();
    statusText("Ses işleniyor… İlk kullanımda model indirilir.")
    const body = new FormData();
    body.append("file", source)
    for (const k of ["normalize", "vad"]) body.append(k, $(k).checked)
    body.append("prompt", $("prompt").value)
    try {
        const r = await fetch("/api/v1/transcriptions", {
            method: "POST",
            body
        })
        const result = await r.json()
        if (!r.ok) throw Error(typeof result.detail === "string" ? result.detail : "Girdiyi kontrol et.")
        data = result
        if (data.segments.length) {
            show();
            statusText("Hazır. Metni sağlanan alanlarda düzenleyebilirsin.")
        } else statusText("Konuşma algılanmadı. Konuşma filtresini kapatarak tekrar dene.")
    } catch (e) {
        statusText(e.message)
    } finally {
        lock(false)
    }
}
$("search").oninput = e => {
    for (const row of $("segments").children) row.hidden = !row.lastChild.value.toLocaleLowerCase("tr").includes(e.target.value.toLocaleLowerCase("tr"))
}

function output(fmt) {
    const segments = data.segments.filter(s => s.text.trim())
    const text = segments.map(s => s.text.trim()).join(" ")
    if (fmt === "TXT") return text
    if (fmt === "JSON") return JSON.stringify({
        ...data,
        text,
        segments
    }, null, 2)
    const v = fmt === "VTT",
        sep = v ? "." : ","
    return (v ? "WEBVTT\n\n" : "") + segments.map((s, i) => (v ? "" : (i + 1) + "\n") + stamp(s.start, sep) + " --> " + stamp(Math.max(s.end, s.start + .001), sep) + "\n" + s.text.trim().replace(/\s+/g, " ") + "\n\n").join("")
}
$("copy").onclick = async () => {
    try {
        await navigator.clipboard.writeText(output("TXT"));
        statusText("Kopyalandı.")
    } catch {
        statusText("Pano izni yok. TXT olarak indirebilirsin.")
    }
}
$("save").onclick = () => {
    const fmt = $("format").value,
        a = document.createElement("a")
    a.href = URL.createObjectURL(new Blob([output(fmt)], {
        type: "text/plain;charset=utf-8"
    }))
    a.download = "transkript." + fmt.toLowerCase();
    a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 5000)
}