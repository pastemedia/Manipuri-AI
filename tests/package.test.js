// End-to-end validation of the embedded bundle without a browser or a network.
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const assert = require("node:assert/strict");
const {test} = require("node:test");
const {spawnSync} = require("node:child_process");
const {performance} = require("node:perf_hooks");
const dist = process.env.MAYEK_DIST || "dist";
const page = fs.readFileSync(path.join(dist, "Mayek.html"), "utf8");
const manifest = JSON.parse(fs.readFileSync(path.join(dist, "manifest.json"), "utf8"));
const get = id => page.split('<script id="'+id+'" type="text/plain">')[1].split("</script>")[0];
const bytes = id => Buffer.from(get(id), "base64");

const vm = require("node:vm");
test("assembled HTML has the expected hash and one self-contained set of model data", () => {
    assert.equal(crypto.createHash("sha256").update(page).digest("hex"), manifest.artifacts["Mayek.html"]);
    assert.ok(!page.includes("@@"));
    assert.equal(bytes("weights").length,manifest.model_bytes);
    assert.ok(manifest.embedded_base64_bytes <= 50000000);
    const inlineJs = page.split("<script>")[1].split("</script>")[0];
    new vm.Script(inlineJs);
});
test("native and wasm use the same weights, tokenizer, decoder and error handling", async () => {
    const instance = (await WebAssembly.instantiate(bytes("engine"))).instance.exports;
    function call(mode,data) {
        const ptr = instance.reserve(data.length);
        new Uint8Array(instance.memory.buffer,ptr,data.length).set(data);
        const n=instance.process(mode);
        return JSON.parse(Buffer.from(instance.memory.buffer,instance.response(),n).toString());
    }
    assert.equal(call(0,bytes("weights")).id,manifest.model_sha256);
    const inputs = ["Where is the public library?", "Hey how are you?",
        "The school will open tomorrow.", "The boy reads a book.",
        "This is our home.", "What time does the sun set?", "10:30",
        "Where are you?", "where are you going", "Where are you from?", "test ".repeat(500)];
    const child = spawnSync("target/release/infer" + (process.platform==="win32"?".exe":""),
        [process.env.MAYEK_MODEL || ".work/round4/mayek.bin"], {input:inputs.join("\n")+"\n", encoding:"utf8"});
    assert.equal(child.status,0);
    const expected = child.stdout.trim().split("\n").map(s=>JSON.parse(s));
    const actual = inputs.map(s=>call(1, Buffer.from(s)));
    assert.deepEqual(actual,expected);
    assert.equal(actual[0].method,"memory");
    assert.deepEqual(actual[7], {method:"grammar", text:"ꯅꯪ ꯀꯗꯥꯏꯗ ꯂꯩꯔꯤꯕꯅꯣ?"});
    assert.equal(actual[8].text, "ꯅꯪ ꯀꯗꯥꯏꯗ ꯆꯠꯂꯤꯕꯅꯣ?");
    assert.equal(actual[9].text, "ꯅꯪ ꯀꯗꯥꯏꯗꯒꯤꯅꯣ?");
    assert.equal(actual.at(-1).error,"Split");
    const valid = actual.findIndex(o => o.method === "model");
    assert.ok(valid>=0, "At least one neural output must decode");
    const runs = [];
    for (let i=0;i<30;i++) {
        const start = performance.now();
        const output = call(2, Buffer.from(inputs[valid]));
        runs.push(performance.now()-start);
        assert.equal(output.text,actual[valid].text);
    }
    runs.sort((a,b)=>a-b);
    console.log("Development CPU, warm wasm decoder only, milliseconds", {
        index:valid,median:runs[15], p95:runs[28], worst:runs[29], above2000:runs.filter(t=>t>2000).length
    });
});
