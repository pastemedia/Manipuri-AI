const el = id => document.getElementById(id);
const source = el("source"), result = el("result"), action = el("action");
const clearButton = el("clear"), copyButton = el("copy");
const statusLine = el("status"), progress = el("progress");
const btnMayek = el("scriptMayek"), btnBeng = el("scriptBeng");
const convIn = el("convIn"), convOut = el("convOut");
const examples = [...document.querySelectorAll(".examples button")];
let worker, model, job, busy = true, ticket = 0, current, bound, started;
let measurements = null;
let savingPiece = false, stopAfterSave = false;
let activeText = "", scriptMode = "mayek";
const rawPieces = [];

// Offline bidirectional Meitei Mayek <-> Bengali script converter (mirrors mayekscript.py)
const zipMap = (a, b) => {
    const ka = [...a], kb = [...b], m = {};
    for (let i = 0; i < ka.length; i++) m[ka[i]] = kb[i];
    return m;
};
const M_BASE = zipMap("ꯀꯁꯂꯃꯄꯅꯆꯇꯈꯉꯊꯋꯌꯍꯎꯏꯐꯑꯒꯓꯔꯕꯖꯗꯘꯙꯚ", "কসলমপনচতখঙথৱযহউইফঅগঝরবজদঘধভ");
const M_FINAL = zipMap("ꯛꯜꯝꯞꯟꯠꯡꯢ", "কলমপনতংই");
const M_SIGNS = zipMap("ꯣꯤꯥꯦꯧꯨꯩꯪ", "োিােৌুৈং");
const M_ATIYA = {"ꯥ":"আ","ꯦ":"এ","ꯩ":"ঐ","ꯣ":"ও","ꯧ":"ঔ"};
const M_CLUST = {"ꯛ":"ꯀ","ꯜ":"ꯂ","ꯝ":"ꯄꯐꯕꯚꯃ","ꯞ":"ꯄ","ꯟ":"ꯇꯊꯗꯙꯅ","ꯠ":"ꯇ"};
const M_PUNCT = zipMap("꯰꯱꯲꯳꯴꯵꯶꯷꯸꯹꯫꯬", "০১২৩৪৫৬৭৮৯।॥");
const B_BASE = zipMap("কখগঘঙচছজঝঞটঠডঢণতথদধনপফবভমযরলশষসহৰৱ", "ꯀꯈꯒꯘꯉꯆꯆꯖꯓꯅꯇꯊꯗꯙꯅꯇꯊꯗꯙꯅꯄꯐꯕꯚꯃꯌꯔꯂꯁꯁꯁꯍꯔꯋ");
const B_FINAL = zipMap("কলমপনতটঙ", "ꯛꯜꯝꯞꯟꯠꯠꯡ");
const B_FVALS = new Set(Object.values(B_FINAL));
const B_SIGNS = Object.assign(zipMap("ািীুূেৈোৌ", "ꯥꯤꯤꯨꯨꯦꯩꯣꯧ"), {"ৃ":"꯭ꯔꯤ"});
const B_OTHER = Object.assign(zipMap("অইঈউঊৎং", "ꯑꯏꯏꯎꯎꯠꯡ"), {"আ":"ꯑꯥ","এ":"ꯑꯦ","ঐ":"ꯑꯩ","ও":"ꯑꯣ","ঔ":"ꯑꯧ","ঋ":"ꯔꯤ"});
const B_SUFF = new Set(["বা","পা","দা","গী","কি","না","গি","খি","লখি","লে","লি","কনি"]);
const B_PUNCT = zipMap("০১২৩৪৫৬৭৮৯।॥", "꯰꯱꯲꯳꯴꯵꯶꯷꯸꯹꯫꯬");
const B_LEX = {"ডাঃ":"ꯗꯥ.","অমগী":"ꯑꯃꯒꯤ","অমনা":"ꯑꯃꯅꯥ","অমদা":"ꯑꯃꯗꯥ","অমনি":"ꯑꯃꯅꯤ","মনিপুরগী":"ꯃꯅꯤꯄꯨꯔꯒꯤ","ঐ":"ꯑꯩ","সিস্তেম":"ꯁꯤꯁ꯭ꯇꯦꯝ","মৈতৈলোন":"ꯃꯩꯇꯩꯂꯣꯟ","মণিপুর":"ꯃꯅꯤꯄꯨꯔ","মনিপুর":"ꯃꯅꯤꯄꯨꯔ","হায়খি":"ꯍꯥꯏꯈꯤ","খংবা":"ꯈꯪꯕꯥ","নং":"ꯅꯪ","ফীদবেক":"ꯐꯤꯗꯕꯦꯛ"};
const M_LEX = {"ꯑꯩ":"ঐ","ꯃꯅꯤꯄꯨꯔ":"মণিপুর","ꯃꯅꯤꯄꯨꯔꯒꯤ":"মনিপুরগী","ꯃꯩꯇꯩꯂꯣꯟ":"মৈতৈলোন","ꯅꯪ":"নং"};

function mayekToBengali(text) {
    const s = text.replace(/[꯰-꯹꯫꯬]/g, ch => M_PUNCT[ch] || ch);
    return s.replace(/[ꯀ-ꯪ꯭]+/g, word => {
        if (M_LEX[word]) return M_LEX[word];
        let out = "", i = 0;
        while (i < word.length) {
            const c = word[i], nxt = word[i + 1] || "";
            if (c === "ꯑ" && M_ATIYA[nxt]) { out += M_ATIYA[nxt]; i += 2; continue; }
            if (M_BASE[c]) out += M_BASE[c];
            else if (M_FINAL[c]) {
                if (c === "ꯠ" && !nxt) out += "ৎ";
                else if (nxt && M_CLUST[c] && M_CLUST[c].includes(nxt)) out += M_FINAL[c] + "্";
                else out += M_FINAL[c];
            } else if (M_SIGNS[c]) out += M_SIGNS[c];
            else if (c === "꯭") out += "্";
            else out += c;
            i++;
        }
        return out;
    });
}

function bengaliToMayek(text) {
    const s = text.normalize("NFC").replace(/[০-৯।॥]/g, ch => B_PUNCT[ch] || ch);
    return s.replace(/[ঀ-ৣৰৱঃ]+/g, raw => {
        if (B_LEX[raw]) return B_LEX[raw];
        const w = raw.replace(/য়/g, "য").replace(/ড়/g, "র").replace(/ঢ়/g, "র");
        const out = [];
        for (let i = 0; i < w.length; i++) {
            const c = w[i], after = w.slice(i + 1);
            if (B_BASE[c]) {
                if (B_FINAL[c] && i > 0 && (!after || after.startsWith("্"))) out.push(B_FINAL[c]);
                else if (B_FINAL[c] && i > 0 && w[i - 1] !== "্" && B_SUFF.has(after)) out.push(B_FINAL[c]);
                else out.push(B_BASE[c]);
            } else if (c === "্" && i > 0 && B_BASE[w[i - 1]]) {
                if (!B_FVALS.has(out[out.length - 1])) out.push("꯭");
            } else if (B_SIGNS[c] && i > 0 && B_BASE[w[i - 1]]) out.push(B_SIGNS[c]);
            else if (B_OTHER[c]) out.push(B_OTHER[c]);
            else out.push(c);
        }
        return out.join("");
    });
}

function formatPieceText(txt) {
    return scriptMode === "bengali" ? mayekToBengali(txt) : txt;
}

function rerenderPieces() {
    result.replaceChildren();
    result.lang = scriptMode === "bengali" ? "mni-Beng" : "mni-Mtei";
    for (const piece of rawPieces) renderNode(piece);
    copyButton.disabled = !result.firstChild;
}

if (btnMayek && btnBeng) {
    btnMayek.onclick = () => {
        scriptMode = "mayek";
        btnMayek.classList.add("active");
        btnBeng.classList.remove("active");
        rerenderPieces();
    };
    btnBeng.onclick = () => {
        scriptMode = "bengali";
        btnBeng.classList.add("active");
        btnMayek.classList.remove("active");
        rerenderPieces();
    };
}

if (convIn && convOut) {
    convIn.oninput = () => {
        const v = convIn.value;
        if (!v.trim()) { convOut.value = ""; return; }
        const hasBeng = /[ঀ-ৣৰৱ]/.test(v), hasMayek = /[ꯀ-ꯪ꯭]/.test(v);
        convOut.value = (hasBeng && !hasMayek) ? bengaliToMayek(v) : mayekToBengali(v);
    };
}

function report(j) {
    el("methods").textContent = j.memory + " saved matches · " + (j.grammar || 0) +
        " grammar drafts · " + j.neural +
        " neural predictions · " + j.gaps + " gaps";
}
function controls() {
    const running = job?.running;
    source.disabled = busy || !!job;
    examples.forEach(b => b.disabled = source.disabled);
    clearButton.disabled = busy || !!running || (!source.value && !result.firstChild);
    const changed = job && model !== job.model;
    action.disabled = (busy && !savingPiece) || (!job && !source.value.trim()) || changed;
    action.textContent = running ? "Stop" : job ? "Resume" : "Translate →";
    copyButton.disabled = !result.firstChild;
    progress.hidden = !job;
    if (job) progress.value = job.offset / activeText.length;
}
function inputChanged() {
    activeText = "";
    rawPieces.length = 0;
    result.replaceChildren();
    el("toast").textContent = "";
    el("methods").textContent = "Results stay on this device";
    el("count").textContent = (source.value.match(/\S+/g) || []).length.toLocaleString() + " words";
    statusLine.textContent = "Unfinished work saves locally.";
    controls();
}
source.oninput = inputChanged;
examples.forEach(b => b.onclick = () => {
    source.value = b.textContent;
    inputChanged();
    source.focus();
});
function fail(message) {
    ticket++;
    busy = true;
    controls();
    el("ready").textContent = "Paused";
    statusLine.textContent = message;
}
function renderNode(piece) {
    const shown = formatPieceText(piece.text);
    if (piece.error) {
        const span = document.createElement("span");
        span.className = "gap";
        span.title = piece.error + " · source position " + (piece.start + 1);
        span.textContent = shown;
        result.append(span);
    } else result.append(document.createTextNode(shown));
}
function display(piece) {
    rawPieces.push(piece);
    renderNode(piece);
    copyButton.disabled = false;
}
async function save(action, next, fragment) {
    busy = true;
    savingPiece = action === "add";
    controls();
    try {
        await journal(action, job, next, fragment);
        job = next;
        savingPiece = false;
        busy = false;
        controls();
        return true;
    } catch (_) {
        savingPiece = false;
        fail("Could not save. Copy the visible work, check storage and reopen in one window.");
        return false;
    }
}
function send(limit = 640) {
    bound = limit;
    current = section(activeText, job.offset, limit);
    worker.postMessage({input:current.input, ticket:++ticket});
}
async function done() {
    const count = job.gaps;
    if (await save("finish", null)) {
        statusLine.textContent = count ? "Review " + count + " untranslated sections marked […]."
            : "Finished. Copy the result before closing.";
    }
}
async function receive(data) {
    if (data.fatal) return fail("The engine stopped. Reopen to resume.");
    if (!job?.running || data.ticket !== ticket) return;
    if (data.error === "Split" && current.input.length > 8) {
        send(Math.floor(current.input.length / 2));
        return;
    }
    const piece = {start:job.offset, error:data.error,
        text:current.prefix + (data.error ? "[…]" : data.text) + current.suffix};
    const next = {...job, offset:current.next, revision:job.revision+1,
        gaps:job.gaps + Number(!!data.error), memory:job.memory + Number(data.method === "memory"),
        grammar:(job.grammar || 0) + Number(data.method === "grammar"),
        neural:job.neural + Number(data.method === "model")};
    if (!await save("add", next, piece)) return;
    display(piece);
    report(job);
    if (started && !measurements) {
        measurements = {start:started, method:data.method, partial:bound < 640, missing:!!data.error};
        const timing = measurements;
        requestAnimationFrame(() => requestAnimationFrame(() => {
            timing.firstSectionMs = performance.now() - timing.start;
            el("methods").dataset.sectionMs = String(Math.round(timing.firstSectionMs));
        }));
    }
    if (job.offset === activeText.length) {
        stopAfterSave = false;
        return done();
    }
    if (stopAfterSave) {
        stopAfterSave = false;
        return pause();
    }
    statusLine.textContent = "Translating · " + Math.floor(progress.value*100) + "% saved";
    send();
}
async function pause() {
    ticket++;
    if (await save("pause", {...job,running:false, revision:job.revision+1}))
        statusLine.textContent = "Stopped. Resume here or clear the saved text.";
}
action.onclick = async () => {
    if (savingPiece) {
        stopAfterSave = true;
        statusLine.textContent = "Stopping after this save…";
        return;
    }
    if (busy) return;
    if (job?.running) return pause();
    started = performance.now();
    measurements = null;
    el("toast").textContent = "";
    if (!job) {
        inputChanged();
        const id = crypto.getRandomValues(new Uint32Array(4)).join("-");
        const initial = {id, model, revision:0, offset:0, running:true, gaps:0, memory:0, neural:0};
        activeText = source.value;
        if (!await save("begin", initial, activeText)) return;
    } else if (!await save("resume", {...job, running:true, revision:job.revision+1})) return;
    statusLine.textContent = "Translating…";
    send();
};
clearButton.onclick = async () => {
    ticket++;
    if (job && !await save("clear", null)) return;
    source.value = "";
    inputChanged();
    source.focus();
};
function copyResult(success) {
    el("toast").textContent = success ? "Copied." : "Clipboard limit reached. Select and copy smaller sections.";
}
copyButton.onclick = async () => {
    try {
        if (window.MayekClipboard) return window.MayekClipboard.copy(result.textContent);
        else await navigator.clipboard.writeText(result.textContent);
        el("toast").textContent = "Copied.";
    } catch (_) {
        const range = document.createRange();
        range.selectNodeContents(result);
        const sel = getSelection();
        sel.removeAllRanges();
        sel.addRange(range);
        el("toast").textContent = document.execCommand("copy") ? "Copied." : "Use the system Copy command on this selection.";
    }
};
function binary(id) {
    const node = el(id), text = node.textContent.trim();
    node.remove();
    const bytes = new Uint8Array(text.length / 4 * 3 - (text.endsWith("==") ? 2 : text.endsWith("=") ? 1 : 0));
    for (let i=0; i<text.length; i+=65536) {
        const chunk = atob(text.slice(i, i+65536));
        for (let j=0; j<chunk.length; j++) bytes[i/4*3+j] = chunk.charCodeAt(j);
    }
    return bytes;
}
async function start() {
    await openJournal();
    const saved = await journal("open");
    source.value = saved?.source || "";
    inputChanged();
    if (saved) {
        activeText = saved.source;
        job = saved.job;
        saved.pieces.forEach(display);
        report(job);
        controls();
    }
    const url = URL.createObjectURL(new Blob([el("worker").textContent], {type:"text/javascript"}));
    worker = new Worker(url);
    worker.onerror = () => fail("The local worker failed. Use an up-to-date Edge or Android WebView.");
    worker.onmessage = async ({data}) => {
        URL.revokeObjectURL(url);
        if (data.id !== "@@HASH@@") return fail("Model integrity check failed. Reinstall this build.");
        worker.onmessage = e => receive(e.data).catch(() => fail("Interrupted. Reopen to resume."));
        model = data.id;
        el("ready").textContent = "Offline · v0.2.0-beta.2";
        busy = false;
        controls();
        const state = resumeState(job, model);
        if (state === "changed") {
            job.running = false;
            controls();
            statusLine.textContent = "Different model. Copy saved work, clear and restart to avoid mixing versions.";
        } else if (state === "paused") statusLine.textContent = "Stopped. Resume when ready.";
        else if (state === "resume") {
            if (job.offset === activeText.length) return done();
            statusLine.textContent = "Resuming saved translation…";
            send();
        }
    };
    const wasm = binary("engine"), weights = binary("weights");
    worker.postMessage({wasm, weights}, [wasm.buffer, weights.buffer]);
}
start().catch(() => fail("Local storage or the engine is unavailable. Check free space and reopen."));
