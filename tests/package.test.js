// End-to-end validation of the embedded/200M bundle without a browser or a network.
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const assert = require("node:assert/strict");
const vm = require("node:vm");
const {test} = require("node:test");
const {spawnSync} = require("node:child_process");
const {performance} = require("node:perf_hooks");
const dist = process.env.MAYEK_DIST || "dist";
const page = fs.readFileSync(path.join(dist, "Mayek.html"), "utf8");
const manifest = JSON.parse(fs.readFileSync(path.join(dist, "manifest.json"), "utf8"));
const is200m = manifest.engine === "IndicTrans2-200M-MTK2";
const get = id => page.split('<script id="'+id+'" type="text/plain">')[1].split("</script>")[0];
const bytes = id => {
    const raw = get(id).trim();
    if (id === "weights" && raw.startsWith("EXTERNAL:")) {
        return fs.readFileSync(path.join(dist, raw.slice("EXTERNAL:".length)));
    }
    return Buffer.from(raw, "base64");
};

test("assembled HTML has the expected hash and valid inline script", () => {
    assert.equal(crypto.createHash("sha256").update(page).digest("hex"), manifest.artifacts["Mayek.html"]);
    assert.ok(!page.includes("@@"));
    assert.equal(bytes("weights").length, manifest.model_bytes);
    if (!is200m) assert.ok(manifest.embedded_base64_bytes <= 50000000);
    const inlineJs = page.split("<script>")[1].split("</script>")[0];
    new vm.Script(inlineJs);
});

test("native and wasm use the same weights, tokenizer, decoder and error handling", async () => {
    const instance = (await WebAssembly.instantiate(bytes("engine"))).instance.exports;
    function call(mode, data) {
        const ptr = instance.reserve(data.length);
        assert.ok(ptr !== 0, "WASM reserve returned null");
        new Uint8Array(instance.memory.buffer, ptr, data.length).set(data);
        const n = instance.process(mode);
        return JSON.parse(Buffer.from(instance.memory.buffer, instance.response(), n).toString());
    }
    assert.equal(call(0, bytes("weights")).id, manifest.model_sha256);
    if (is200m) {
        // Also verify 4 MB chunked zero-OOM streaming ABI (alloc_model + write_chunk + process(0))
        const w = bytes("weights");
        assert.equal(instance.alloc_model(w.length), 1);
        const CHUNK = 4 * 1024 * 1024;
        for (let off = 0; off < w.length; off += CHUNK) {
            const slice = w.subarray(off, Math.min(off + CHUNK, w.length));
            const ptr = instance.write_chunk(off, slice.length);
            assert.ok(ptr !== 0, "write_chunk returned null");
            new Uint8Array(instance.memory.buffer, ptr, slice.length).set(slice);
        }
        const n = instance.process(0);
        const res = JSON.parse(Buffer.from(instance.memory.buffer, instance.response(), n).toString());
        assert.equal(res.id, manifest.model_sha256);
    }
    const inputs = is200m
        ? [
            "They escaped by the skin of their teeth.",
            "Where is the public library?",
            "Don't forget to lock the door before sleeping.",
            "My mother is cooking vegetables in the kitchen.",
            "10:30",
            "test ".repeat(500),
          ]
        : [
            "Where is the public library?", "Hey how are you?",
            "The school will open tomorrow.", "The boy reads a book.",
            "This is our home.", "What time does the sun set?", "10:30",
            "Where are you?", "where are you going", "Where are you from?", "test ".repeat(500),
          ];
    const modelArg = process.env.MAYEK_MODEL || (is200m ? path.join(dist, "model.bin") : ".work/round4/mayek.bin");
    const child = spawnSync(
        "target/release/infer" + (process.platform === "win32" ? ".exe" : ""),
        [modelArg],
        {input: inputs.join("\n") + "\n", encoding: "utf8"}
    );
    assert.equal(child.status, 0);
    const expected = child.stdout.trim().split("\n").map(s => JSON.parse(s));
    const actual = inputs.map(s => call(1, Buffer.from(s)));
    assert.deepEqual(actual, expected);
    assert.equal(actual[0].method, "memory");
    assert.equal(actual.at(-1).error, "Split");
    if (!is200m) {
        assert.deepEqual(actual[7], {method: "grammar", text: "ꯅꯪ ꯀꯗꯥꯏꯗ ꯂꯩꯔꯤꯕꯅꯣ?"});
        assert.equal(actual[8].text, "ꯅꯪ ꯀꯗꯥꯏꯗ ꯆꯠꯂꯤꯕꯅꯣ?");
        assert.equal(actual[9].text, "ꯅꯪ ꯀꯗꯥꯏꯗꯒꯤꯅꯣ?");
    }
    const valid = actual.findIndex(o => o.method === "model");
    assert.ok(valid >= 0, "At least one neural output must decode");
    const iters = is200m ? 3 : 30;
    const runs = [];
    for (let i = 0; i < iters; i++) {
        const start = performance.now();
        const output = call(2, Buffer.from(inputs[valid]));
        runs.push(performance.now() - start);
        assert.equal(output.text, actual[valid].text);
    }
    runs.sort((a, b) => a - b);
    console.log("Development CPU, warm wasm decoder (" + (is200m ? "200M" : "compact") + "), ms", {
        index: valid,
        median: runs[Math.floor(runs.length / 2)],
        worst: runs[runs.length - 1],
    });
});
