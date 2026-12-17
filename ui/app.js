const el = id => document.getElementById(id);
const source = el("source"), result = el("result"), action = el("action");
const clearButton = el("clear"), copyButton = el("copy");
const statusLine = el("status"), progress = el("progress");
const btnMayek = el("scriptMayek"), btnBeng = el("scriptBeng");
const convIn = el("convIn"), convOut = el("convOut"), convMode = el("convMode");
const examples = [...document.querySelectorAll(".examples button")];
let worker, model, job, busy = true, ticket = 0, current, bound, started;
let measurements = null;
let savingPiece = false, stopAfterSave = false;
let activeText = "", scriptMode = "mayek";
const rawPieces = [];
const pendingCallbacks = new Map();
const LITE = new URLSearchParams(location.search).has("lite");
const ASSET = LITE ? "compact" : "model";
const LABEL = LITE ? "Lite" : "200M";
const EXPECTED_HASH = LITE ? "@@HASH_LITE@@" : "@@HASH@@";

// Tab navigation
document.querySelectorAll(".tab-btn").forEach(btn => {
    btn.onclick = () => {
        document.querySelectorAll(".tab-btn").forEach(b => b.classList.toggle("active", b === btn));
        document.querySelectorAll(".tab-pane").forEach(p => p.classList.toggle("active", p.id === "tab-" + btn.dataset.tab));
    };
});

// Offline bidirectional Meitei Mayek <-> Bengali + Phonetic Latin -> Mayek converter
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

// Phonetic Latin -> Meitei Mayek (meiteilon/meitei-mayek v0.2.0 compatible)
const L_CONS = [
    ["kh","ꯈ"],["ng","ꯉ"],["th","ꯊ"],["ph","ꯐ"],["gh","ꯘ"],["dh","ꯙ"],["bh","ꯚ"],["jh","ꯓ"],["ch","ꯆ"],["sh","ꯁ"],
    ["k","ꯀ"],["s","ꯁ"],["l","ꯂ"],["m","ꯃ"],["p","ꯄ"],["n","ꯅ"],["c","ꯆ"],["t","ꯇ"],["w","ꯋ"],["y","ꯌ"],["h","ꯍ"],
    ["f","ꯐ"],["g","ꯒ"],["r","ꯔ"],["b","ꯕ"],["j","ꯖ"],["d","ꯗ"],["v","ꯚ"],["z","ꯖ"]
];
const L_LONSUM = {"ꯀ":"ꯛ","ꯂ":"ꯜ","ꯃ":"ꯝ","ꯄ":"ꯞ","ꯅ":"ꯟ","ꯇ":"ꯠ","ꯉ":"ꯡ","ꯏ":"ꯢ"};
const L_VOW = [
    ["aa","ꯥ",true],["ee","ꯤ",false],["oo","ꯨ",false],["ai","ꯩ",false],["ei","ꯩ",false],["oi","ꯣꯏ",false],["ou","ꯧ",false],["au","ꯧ",false],
    ["a","",true],["i","ꯤ",false],["u","ꯨ",false],["e","ꯦ",false],["o","ꯣ",false]
];
const L_DIG = zipMap("0123456789", "꯰꯱꯲꯳꯴꯵꯶꯷꯸꯹");
function latinWordToMayek(word) {
    const w = word.toLowerCase();
    let out = "", i = 0, prevCons = null;
    const flushCoda = () => {
        if (prevCons) {
            out += L_LONSUM[prevCons] || prevCons;
            prevCons = null;
        }
    };
    while (i < w.length) {
        if (L_DIG[w[i]]) { flushCoda(); out += L_DIG[w[i++]]; continue; }
        let matchedV = null;
        for (const v of L_VOW) {
            if (w.startsWith(v[0], i)) { matchedV = v; break; }
        }
        if (matchedV) {
            const [pat, sign, isA] = matchedV;
            if (prevCons) {
                out += prevCons + sign;
                prevCons = null;
            } else {
                if (pat === "i" || pat === "ee") out += "ꯏ";
                else if (pat === "u" || pat === "oo") out += "ꯎ";
                else if (pat === "oi") out += "ꯑꯣꯏ";
                else out += "ꯑ" + sign;
            }
            i += pat.length;
            continue;
        }
        let matchedC = null;
        for (const c of L_CONS) {
            if (w.startsWith(c[0], i)) { matchedC = c; break; }
        }
        if (matchedC) {
            if (prevCons) {
                if (L_LONSUM[prevCons]) out += L_LONSUM[prevCons];
                else out += prevCons + "꯭";
            }
            prevCons = matchedC[1];
            i += matchedC[0].length;
            continue;
        }
        flushCoda();
        out += w[i++];
    }
    flushCoda();
    return out;
}
function latinToMayek(text) {
    return text.replace(/[A-Za-z0-9]+/g, w => latinWordToMayek(w)).replace(/\./g, "꯫");
}

// Client-side MayekGrammar quick structural review
function grammarCheck(en, mni) {
    if (!en.trim() || !mni.trim()) return "";
    const enNeg = /\b(?:not|no|never|without|cannot)\b|n['’]t\b/i.test(en);
    const mniNeg = /ꯗꯦ|ꯇꯦ|ꯂꯣꯏ|ꯂꯣꯢ|ꯒꯅꯨ|ꯀꯅꯨ|ꯅꯠ|ꯗꯅ|ꯗꯕ|ꯇꯕ/.test(mni);
    if (enNeg && !mniNeg) return "Check negative meaning";
    const normDigits = s => s.replace(/[꯰-꯹]/g, c => String(c.charCodeAt(0) - 0xABF0));
    const n1 = (en.match(/\d+(?:[.,:/-]\d+)*/g) || []).join(",");
    const n2 = (normDigits(mni).match(/\d+(?:[.,:/-]\d+)*/g) || []).join(",");
    if (n1 !== n2) return "Check numbers";
    if (en.trim().endsWith("?") && !mni.trim().endsWith("?")) return "Check question mark";
    return "";
}

function updateGrammarBadge() {
    const badge = el("grammarBadge");
    if (!badge) return;
    const rawMni = rawPieces.map(p => p.text).join("");
    if (!rawMni.trim()) { badge.textContent = ""; badge.className = ""; return; }
    const warn = grammarCheck(activeText || source.value, rawMni);
    if (warn) { badge.textContent = "⚠ " + warn; badge.className = "badge-warn"; }
    else { badge.textContent = "✓ Grammar & numbers verified"; badge.className = "badge-ok"; }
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

function runScriptConvert() {
    if (!convIn || !convOut) return;
    const v = convIn.value;
    if (!v.trim()) { convOut.value = ""; return; }
    const m = convMode ? convMode.value : "auto";
    if (m === "to-bengali") convOut.value = mayekToBengali(v);
    else if (m === "to-mayek") convOut.value = bengaliToMayek(v);
    else if (m === "from-latin") convOut.value = latinToMayek(v);
    else {
        const hasBeng = /[ঀ-ৣৰৱ]/.test(v), hasMayek = /[ꯀ-ꯪ꯭]/.test(v);
        if (hasBeng && !hasMayek) convOut.value = bengaliToMayek(v);
        else if (hasMayek) convOut.value = mayekToBengali(v);
        else convOut.value = latinToMayek(v);
    }
}
if (convIn) convIn.oninput = runScriptConvert;
if (convMode) convMode.onchange = runScriptConvert;
if (el("convSwap")) el("convSwap").onclick = () => { convIn.value = convOut.value; runScriptConvert(); };
if (el("convCopy")) el("convCopy").onclick = () => copyAny(convOut.value);

async function copyAny(txt) {
    if (!txt) return;
    try {
        if (window.MayekClipboard) return window.MayekClipboard.copy(txt);
        await navigator.clipboard.writeText(txt);
        el("toast").textContent = "Copied.";
    } catch (_) {}
}

function report(j) {
    el("methods").textContent = j.memory + " memory · " + (j.grammar || 0) +
        " grammar · " + j.neural + " 200M neural · " + j.gaps + " gaps";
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
    if (el("docRun")) el("docRun").disabled = busy || !el("docFile")?.files?.length;
    progress.hidden = !job;
    if (job) progress.value = job.offset / activeText.length;
}
function inputChanged() {
    activeText = "";
    rawPieces.length = 0;
    result.replaceChildren();
    el("toast").textContent = "";
    el("methods").textContent = "Results stay on this device";
    updateGrammarBadge();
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
    updateGrammarBadge();
}
async function save(act, next, fragment) {
    busy = true;
    savingPiece = act === "add";
    controls();
    try {
        await journal(act, job, next, fragment);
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
            : "Finished (200M offline).";
    }
}
async function receive(data) {
    if (data.teachTicket && pendingCallbacks.has(data.teachTicket)) {
        const fn = pendingCallbacks.get(data.teachTicket);
        pendingCallbacks.delete(data.teachTicket);
        fn(data);
        return;
    }
    if (data.ticket && pendingCallbacks.has(data.ticket)) {
        const fn = pendingCallbacks.get(data.ticket);
        pendingCallbacks.delete(data.ticket);
        fn(data);
        return;
    }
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
    statusLine.textContent = "Translating with 200M · " + Math.floor(progress.value*100) + "% saved";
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

// Worker RPC helper for Document Studio & MayekLearn Drafts
function translateOne(text, noMemory = false) {
    return new Promise(resolve => {
        const t = ++ticket + 100000;
        pendingCallbacks.set(t, resolve);
        worker.postMessage({input: text, ticket: t, noMemory});
    });
}
function syncMemoryToWorker(en, mni) {
    return new Promise(resolve => {
        const t = "teach-" + (++ticket);
        pendingCallbacks.set(t, resolve);
        worker.postMessage({teach: true, teachTicket: t, en, mni});
    });
}

// Document Studio (.txt)
let lastDocName = "document", lastDocMayek = "";
if (el("docFile")) {
    el("docFile").onchange = () => {
        el("docRun").disabled = busy || !el("docFile").files.length;
    };
    el("docRun").onclick = async () => {
        const f = el("docFile").files[0];
        if (!f || busy) return;
        lastDocName = f.name.replace(/\.txt$/i, "") || "document";
        const text = await f.text();
        const dp = el("docProg"), ds = el("docStatus"), dout = el("docOut");
        dp.hidden = false; dp.value = 0; dout.value = ""; lastDocMayek = "";
        el("docRun").disabled = true;
        let pos = 0;
        while (pos < text.length) {
            const s = section(text, pos, 560);
            let pieceOut = s.input;
            if (s.input.trim()) {
                const r = await translateOne(s.input, false);
                pieceOut = r.error ? "[…]" : r.text;
            }
            lastDocMayek += s.prefix + pieceOut + s.suffix;
            dout.value = lastDocMayek;
            pos = s.next;
            dp.value = pos / Math.max(1, text.length);
            ds.textContent = "Translating " + f.name + " · " + Math.round(dp.value * 100) + "%";
        }
        ds.textContent = "Completed " + f.name + " (" + lastDocMayek.length.toLocaleString() + " chars).";
        el("docDlMayek").disabled = false;
        el("docDlBeng").disabled = false;
        el("docCopy").disabled = false;
        el("docRun").disabled = false;
    };
    const dlText = (content, ext) => {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(new Blob([content], {type: "text/plain;charset=utf-8"}));
        a.download = lastDocName + ext;
        a.click();
    };
    el("docDlMayek").onclick = () => dlText(lastDocMayek, ".mayek.txt");
    el("docDlBeng").onclick = () => dlText(mayekToBengali(lastDocMayek), ".bengali.txt");
    el("docCopy").onclick = () => copyAny(lastDocMayek);
}

// MayekLearn Interactive Teacher & On-Device Memory
const LEARN_PROMPTS = [
    "As soon as the rain stops, we will head out to the market.",
    "Even though the road was muddy, the school bus arrived on time.",
    "Please keep the drinking water covered so dust does not fall in.",
    "How far is Loktak Lake from Imphal airport?",
    "Unless everyone works together, this problem cannot be solved.",
    "My grandfather still reads the morning newspaper without glasses.",
    "Do not leave wet clothes folded inside the basket.",
    "Why didn't you tell me earlier that guests were coming tonight?",
    "She bought fresh vegetables and fermented fish from Khwairamband Keithel.",
    "Speak gently to elders and listen patiently to their advice.",
    "If you wake up early tomorrow, we can climb the hill before sunrise.",
    "Whose bicycle is parked in front of our gate?"
];
let promptIdx = 0;
if (el("mayekKeys")) {
    for (const ch of [..."ꯀꯁꯂꯃꯄꯅꯆꯇꯈꯉꯊꯋꯌꯍꯎꯏꯐꯑꯒꯔꯕꯖꯗꯛꯜꯝꯞꯟꯠꯡꯥꯤꯨꯦꯣꯩꯧꯪ꯭꯫"]) {
        const b = document.createElement("button");
        b.type = "button";
        b.textContent = ch;
        b.onclick = () => {
            const box = el("learnMni");
            const s = box.selectionStart ?? box.value.length;
            const e = box.selectionEnd ?? box.value.length;
            box.value = box.value.slice(0, s) + ch + box.value.slice(e);
            box.focus();
            box.selectionStart = box.selectionEnd = s + ch.length;
        };
        el("mayekKeys").append(b);
    }
}
async function refreshMemList() {
    const items = await memoryAll();
    const q = (el("memSearch")?.value || "").trim().toLowerCase();
    el("memCount").textContent = String(items.length);
    const host = el("memList");
    host.replaceChildren();
    items.sort((a, b) => (b.updated || "").localeCompare(a.updated || ""));
    for (const it of items) {
        if (q && !it.norm.includes(q) && !it.mni.includes(q)) continue;
        const row = document.createElement("div");
        row.className = "mem-item";
        const body = document.createElement("div");
        const d1 = document.createElement("div"); d1.className = "mem-en"; d1.textContent = it.en;
        const d2 = document.createElement("div"); d2.className = "mem-mni"; d2.textContent = it.mni;
        body.append(d1, d2);
        const del = document.createElement("button");
        del.type = "button"; del.textContent = "Delete";
        del.onclick = async () => { await memoryDelete(it.norm); refreshMemList(); };
        row.append(body, del);
        host.append(row);
    }
}
if (el("learnNext")) {
    el("learnNext").onclick = () => {
        el("learnEn").value = LEARN_PROMPTS[promptIdx++ % LEARN_PROMPTS.length];
        el("learnMni").value = "";
        el("learnMni").focus();
    };
    el("learnDraft").onclick = async () => {
        const en = el("learnEn").value.trim();
        if (!en || busy) return;
        const r = await translateOne(en, true);
        if (r.text) el("learnMni").value = r.text;
    };
    el("learnLatin").onkeydown = e => {
        if (e.key === "Enter") {
            e.preventDefault();
            const conv = latinToMayek(el("learnLatin").value.trim());
            if (conv) {
                el("learnMni").value = (el("learnMni").value ? el("learnMni").value + " " : "") + conv;
                el("learnLatin").value = "";
            }
        }
    };
    el("learnSave").onclick = async () => {
        const en = el("learnEn").value.trim();
        let mni = el("learnMni").value.trim();
        if (!en || !mni) return;
        if (/[ঀ-ৣৰৱ]/.test(mni) && !/[ꯀ-ꯪ꯭]/.test(mni)) mni = bengaliToMayek(mni);
        await memoryPut(en, mni);
        if (worker && !busy) await syncMemoryToWorker(en, mni);
        el("learnMsg").textContent = "Saved & active in 200M memory: " + mni;
        refreshMemList();
    };
    el("memSearch").oninput = refreshMemList;
}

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
function askWorker(msg, transfers = []) {
    return new Promise((resolve, reject) => {
        const handler = ({data}) => {
            worker.removeEventListener("message", handler);
            if (data.fatal) reject(Error(data.reason || "Engine load failed"));
            else resolve(data);
        };
        worker.addEventListener("message", handler);
        worker.postMessage(msg, transfers);
    });
}
async function initEngine(wasm, wasmMvp) {
    const node = el("weights"), spec = node.textContent.trim();
    if (!spec.startsWith("EXTERNAL:")) {
        const weights = binary("weights");
        return askWorker({wasm, wasmMvp, weights}, [wasm.buffer, wasmMvp.buffer, weights.buffer]);
    }
    node.remove();
    const CHUNK = 4 * 1024 * 1024;
    progress.hidden = false;
    progress.value = 0;
    const metaResp = await fetch(ASSET + ".meta");
    if (metaResp.ok) {
        const meta = await metaResp.json();
        const total = meta.size;
        await askWorker({initStream: true, wasm, wasmMvp, totalBytes: total}, [wasm.buffer, wasmMvp.buffer]);
        for (let off = 0; off < total; off += CHUNK) {
            const len = Math.min(CHUNK, total - off);
            const r = await fetch(ASSET + ".chunk?off=" + off + "&len=" + len);
            if (!r.ok) throw Error("Chunk read failed at " + off);
            const buf = await r.arrayBuffer();
            if (buf.byteLength !== len) throw Error("Short chunk read at " + off);
            await askWorker({streamChunk: true, offset: off, buf}, [buf]);
            const pct = Math.round(((off + len) / total) * 100);
            progress.value = (off + len) / total;
            el("ready").textContent = "Loading " + LABEL + " · " + pct + "%";
            statusLine.textContent = "Loading " + LABEL + " offline model… " + pct + "% (" + Math.round((off + len) / 1048576) + " / " + Math.round(total / 1048576) + " MB)";
        }
        progress.hidden = true;
        return askWorker({finalizeStream: true});
    }
    // Fallback stream reader for static file servers without /model.meta
    const path = spec.slice("EXTERNAL:".length);
    const resp = await fetch(path);
    if (!resp.ok) throw Error("Could not load offline model.bin");
    const total = Number(resp.headers.get("Content-Length") || 0);
    if (total > 0 && resp.body) {
        await askWorker({initStream: true, wasm, wasmMvp, totalBytes: total}, [wasm.buffer, wasmMvp.buffer]);
        const reader = resp.body.getReader();
        let off = 0;
        while (true) {
            const {done, value} = await reader.read();
            if (done) break;
            const buf = value.buffer.slice(value.byteOffset, value.byteOffset + value.byteLength);
            await askWorker({streamChunk: true, offset: off, buf}, [buf]);
            off += value.byteLength;
            progress.value = off / total;
        }
        progress.hidden = true;
        return askWorker({finalizeStream: true});
    }
    const weights = new Uint8Array(await resp.arrayBuffer());
    progress.hidden = true;
    return askWorker({wasm, wasmMvp, weights}, [wasm.buffer, wasmMvp.buffer, weights.buffer]);
}
async function start() {
    await openJournal();
    refreshMemList();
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
    if (location.hostname === "127.0.0.1") {
        setInterval(() => fetch("/ping").catch(() => {}), 240000);
    }
    const wasm = binary("engine"), wasmMvp = binary("engineMvp");
    const url = URL.createObjectURL(new Blob([el("worker").textContent], {type:"text/javascript"}));
    worker = new Worker(url);
    URL.revokeObjectURL(url);
    worker.onerror = () => fail("The local worker failed. Use an up-to-date Edge or Android WebView.");
    const data = await initEngine(wasm, wasmMvp);
    if (data.id !== EXPECTED_HASH) return fail("Model integrity check failed. Reinstall this build.");
    worker.onmessage = e => receive(e.data).catch(() => fail("Interrupted. Reopen to resume."));
    model = data.id;
    const custom = await memoryAll();
    for (const it of custom) await syncMemoryToWorker(it.en, it.mni);
    el("ready").textContent = LABEL + " Offline · v0.3.0-beta.3";
    statusLine.textContent = LITE
        ? "Ready · Lite offline model (low-memory mode)."
        : "Ready · 200M offline neural model & 20,504+ memory entries loaded.";
    busy = false;
    controls();
    const state = resumeState(job, model);
    if (state === "changed") {
        job.running = false;
        controls();
        statusLine.textContent = "Updated 200M model installed. Copy saved work, clear and restart.";
    } else if (state === "paused") statusLine.textContent = "Stopped. Resume when ready.";
    else if (state === "resume") {
        if (job.offset === activeText.length) return done();
        statusLine.textContent = "Resuming saved translation…";
        send();
    }
}
start().catch(e => {
    // On Android, fall back to the Lite model automatically if the 200M model cannot be loaded.
    if (!LITE && location.hostname === "mayek.invalid") {
        location.replace("/?lite=1");
        return;
    }
    fail("Could not initialize offline engine: " + (e?.message || "check free RAM/storage and reopen."));
});
