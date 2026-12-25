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
    for (const id of ["restore", "drop", "record", "clear", "file", "normalize", "vad", "prompt"]) $(id).disabled = b
    $("run").disabled = b || !source
}

function reset() {
    dirty = false
    historyStack.length = 0
    $("undo").disabled = true
    $("review").setAttribute("aria-pressed", "false")
    data = null;
    $("segments").replaceChildren();
    $("result").hidden = true;
    $("empty").hidden = false;
    $("search").value = ""
}

function select(file, force = false) {
    if (!force && !canDiscard()) return
    if (file && file.size > 200 * 1024 ** 2) return statusText("200 MiB'dan küçük bir dosya seç.")
    reset();
    source = file;
    $("file").value = "";
    $("name").textContent = file?.name || "Dosya seç veya buraya bırak"
    if (audio.src) URL.revokeObjectURL(audio.src)
    audio.removeAttribute("src");
    audio.hidden = $("playback").hidden = !file
    if (file) audio.src = URL.createObjectURL(file)
    audio.load();
    audio.playbackRate = Number($("speed").value);
    statusText("");
    lock(false)
}
$("clear").onclick = () => {
    if (!canDiscard()) return;
    select(null, true);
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
    if (!canDiscard()) return;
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
            }), true)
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
    active = -1
    $("segments").replaceChildren()
    $("result").hidden = false;
    $("empty").hidden = true
    $("info").textContent = data.duration + " sn ses · " + data.elapsed + " sn işlem · " + data.segments.length + " bölüm"
    const metrics=data.audio
    $("readings").hidden=!metrics
    if(metrics){
        const warnings=[]
        if(metrics.rms_dbfs < -40)warnings.push("Ses seviyesi düşük. Mikrofon mesafesini kontrol et.")
        if(metrics.near_full_scale_pct >= .1)warnings.push("Kayıtta kırpılma olabilir. Yüksek sesli yerleri dinle.")
        $("levels").textContent = "RMS "+metrics.rms_dbfs+" dBFS · Tam ölçeğe yakın örnek %"+metrics.near_full_scale_pct+" · Kazanç ×"+metrics.gain+" "+warnings.join(" ")
    }
    for (const [index, s] of data.segments.entries()) {
        const row = document.createElement("div"),
            btn = document.createElement("button"),
            area = document.createElement("textarea")
        row.className = "cue";
        btn.textContent = stamp(s.start).slice(0, 8)
        btn.disabled = !source;
        btn.onclick = () => {
            audio.currentTime = s.start;
            audio.play().catch(() => statusText("Tarayıcı bu ses biçimini oynatamıyor."))
        }
        area.value = s.text;
        area.setAttribute("aria-label", btn.textContent + " bölümü")
        area.onfocus = () => {
            area.dataset.snapshot = "pending"
        }
        area.oninput = () => {
            if (area.dataset.snapshot === "pending") {
                remember([index]);
                area.dataset.snapshot = "done"
            }
            dirty = true
            s.text = area.value;
            delete s.words;
            row.classList.remove("uncertain");
            stats()
        }
        if (s.words?.some(w => w.probability < .65)) {
            row.classList.add("uncertain")
            btn.title = "Düşük olasılık: " + s.words.filter(w => w.probability < .65).map(w => w.word).join(", ")
            area.setAttribute("aria-description", btn.title)
        }
        row.append(btn, area);
        $("segments").append(row)
    }
    filterRows()
}
let dirty = false,
    jobPath = null,
    cancelled = false
const historyStack = []

function canDiscard() {
    return !dirty || confirm("Düzenlemelerin silinecek. Önce JSON indirmek için İptal seç. Devam edilsin mi?")
}
window.onbeforeunload = e => {
    if (dirty || jobPath) {
        e.preventDefault();
        e.returnValue = ""
    }
}

function remember(indices) {
    historyStack.push(indices.map(i => [i, {
        ...data.segments[i]
    }]))
    if (historyStack.length > 30) historyStack.shift()
    $("undo").disabled = false
}
$("undo").onclick = () => {
    for (const [i, s] of historyStack.pop()) data.segments[i] = s
    $("undo").disabled = !historyStack.length
    dirty = true;
    show()
}

function stats() {
    const count = data.segments.reduce((n, s) => n + (s.text.match(/\S+/g)?.length || 0), 0)
    const flagged = document.querySelectorAll(".uncertain").length
    $("summary").textContent = count + " kelime · " + flagged + " bölümde düşük olasılık"
}

function matches(t) {
    return t.toLocaleLowerCase("tr").includes($("search").value.toLocaleLowerCase("tr"))
}

function filterRows() {
    const review = $("review").getAttribute("aria-pressed") === "true"
    for (const row of $("segments").children) row.hidden = !matches(row.lastChild.value) || (review && !row.classList.contains("uncertain"))
    stats()
}
$("review").onclick = () => {
    $("review").setAttribute("aria-pressed", String($("review").getAttribute("aria-pressed") !== "true"))
    filterRows()
}
$("search").oninput = filterRows
$("replace").onclick = () => {
    const q = $("search").value
    if (!q) return statusText("Önce aranacak ifadeyi yaz.")
    const ids = data.segments.flatMap((s, i) => matches(s.text) ? [i] : [])
    if (!ids.length) return statusText("Eşleşme bulunamadı.")
    const replacement = prompt(ids.length + " bölümde tüm eşleşmeler değiştirilecek. Yeni ifade:", q)
    if (replacement === null) return
    remember(ids)
    for (const i of ids) {
        const s = data.segments[i],
            key = q.toLocaleLowerCase("tr"),
            lower = s.text.toLocaleLowerCase("tr")
        let pos = 0,
            out = "",
            idx
        while ((idx = lower.indexOf(key, pos)) !== -1) {
            out += s.text.slice(pos, idx) + replacement;
            pos = idx + key.length
        }
        s.text = out + s.text.slice(pos);
        delete s.words
    }
    dirty = true;
    $("search").value = "";
    $("review").setAttribute("aria-pressed", "false");
    show()
}
$("speed").onchange = () => audio.playbackRate = Number($("speed").value)
$("back").onclick = () => audio.currentTime = Math.max(0, audio.currentTime - 5)
let active = -1
audio.ontimeupdate = () => {
    if (!data) return
    const i = data.segments.findIndex(s => audio.currentTime >= s.start && audio.currentTime < s.end)
    if (i !== active) {
        $("segments").children[active]?.classList.remove("playing")
        const row = $("segments").children[i]
        row?.classList.add("playing")
        if (row && !row.hidden && !$("segments").contains(document.activeElement)) $("segments").scrollTop = Math.max(0, row.offsetTop - 30)
        active = i
    }
}
$("restore").onclick = () => $("project").click()
$("project").onchange = async e => {
    const file = e.target.files[0];
    e.target.value = ""
    if (!file || !canDiscard()) return
    lock(true)
    try {
        if (file.size > 10 * 1024 ** 2) throw Error()
        const obj = JSON.parse(await file.text())
        const time = x => Number.isFinite(x) && x >= 0 && x <= 86400
        if (!time(obj.duration) || !Number.isFinite(obj.elapsed) || !Array.isArray(obj.segments) || !obj.segments.length || obj.segments.length > 5000) throw Error()
        for (const s of obj.segments) {
            if (!time(s.start) || !time(s.end) || s.end < s.start || typeof s.text !== "string") throw Error()
            if (s.words !== undefined && (!Array.isArray(s.words) || !s.words.every(w => typeof w.word === "string" && Number.isFinite(w.probability)))) throw Error()
        }
        reset();
        data = obj;
        show()
        statusText(source ? "JSON açıldı. Seçili ses ile zamanları kontrol et." : "JSON açıldı. Ses olmadan düzenleme modu.")
    } catch {
        statusText("Geçerli bir SesMetin JSON dosyası seç (en fazla 10 MiB ve 5000 bölüm).")
    } finally {
        lock(false)
    }
}
$("cancel").onclick = () => {
    cancelled = true
    statusText("İptal ediliyor…")
    if (jobPath) fetch(jobPath, {
        method: "DELETE"
    }).catch(() => {})
}
async function request(url, options) {
    const r = await fetch(url, options)
    const body = await r.json()
    if (!r.ok) throw Error(typeof body.detail === "string" ? body.detail : "Girdiyi kontrol et.")
    return body
}
$("run").onclick = async () => {
    if (!canDiscard()) return
    lock(true);
    cancelled = false
    $("activity").hidden = false;
    $("meter").value = 0
    $("result").hidden = true
    statusText("Kayıt yükleniyor…")
    const body = new FormData()
    body.append("file", source)
    for (const k of ["normalize", "vad"]) body.append(k, $(k).checked)
    body.append("prompt", $("prompt").value)
    try {
        const job = await request("/api/v1/jobs", {
            method: "POST",
            body
        })
        jobPath = "/api/v1/jobs/" + job.id
        const stages = {
            queued: "Sırada",
            decoding: "Ses hazırlanıyor",
            loading: "Model yükleniyor",
            transcribing: "Konuşma tanınıyor"
        }
        while (!cancelled) {
            const state = await request(jobPath + "?result=true")
            if (cancelled) break
            if (state.state === "failed") throw Error(state.error)
            if (state.state === "completed") {
                if (!state.result.segments.length) throw Error("Konuşma algılanmadı. Konuşma filtresini kapatarak tekrar dene.")
                reset();
                data = state.result;
                show();
                statusText("Hazır. Devam etmek için JSON olarak saklayabilirsin.");
                break
            }
            $("meter").value = state.progress
            statusText(stages[state.state] + " · %" + state.progress)
            await new Promise(resolve => setTimeout(resolve, 600))
        }
    } catch (e) {
        statusText(e.message)
    } finally {
        if (jobPath) fetch(jobPath, {
            method: "DELETE"
        }).catch(() => {})
        jobPath = null
        if (cancelled) statusText("İptal istendi. Çalışan işlem ilk kontrol noktasında duracak.")
        $("activity").hidden = true;
        $("result").hidden = !data;
        lock(false)
    }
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