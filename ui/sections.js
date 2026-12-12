// Offsets are UTF-16 indexes in the immutable source saved with a job.
function section(text, start, bound = 640) {
    let begin = start;
    while (begin < text.length && /\s/.test(text[begin])) begin++;
    let end = begin;
    let space = -1;
    const limit = Math.min(begin + bound, text.length);
    for (; end < limit; end++) {
        const ch = text[end];
        if (/[\r\n]/.test(ch)) break;
        if (/\s/.test(ch)) space = end;
        if (!/[.!?]/.test(ch)) continue;
        if (ch === "." && /(?:\b(?:mr|mrs|ms|dr|prof|st|vs|e\.g|i\.e)|\b[A-Z])$/i.test(text.slice(begin, end))) continue;
        let after = end + 1;
        while (after < limit && /[.!?"'”’)]/.test(text[after])) after++;
        if (after === text.length || /\s/.test(text[after])) {
            end = after;
            break;
        }
    }
    if (end === limit && end < text.length && !/\s/.test(text[end]) && space > begin) end = space;
    if (end < text.length && /[\uDC00-\uDFFF]/.test(text[end])) end--;
    let next = end;
    while (next < text.length && /\s/.test(text[next])) next++;
    if (next <= start) throw Error("Could not split this section.");
    return { prefix: text.slice(start, begin), input: text.slice(begin, end),
             suffix: text.slice(end, next), next };
}

function resumeState(job, model) {
    if (!job) return "empty";
    if (job.model !== model) return "changed";
    return job.running ? "resume" : "paused";
}

if (typeof module !== "undefined") module.exports = { section, resumeState };
