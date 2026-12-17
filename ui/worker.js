let engine;
const encoder = new TextEncoder(), decoder = new TextDecoder();
function readResponse(n) {
    return JSON.parse(decoder.decode(new Uint8Array(engine.memory.buffer, engine.response(), n)));
}
function call(mode, data) {
    const ptr = engine.reserve(data.byteLength);
    if (!ptr) throw Error("Model too large.");
    new Uint8Array(engine.memory.buffer, ptr, data.length).set(data);
    return readResponse(engine.process(mode));
}
// Prefer the SIMD build (~6x faster); fall back to the MVP build on older WebViews.
async function instantiate(wasm, wasmMvp) {
    try {
        return (await WebAssembly.instantiate(wasm)).instance.exports;
    } catch (e) {
        if (!wasmMvp) throw e;
        return (await WebAssembly.instantiate(wasmMvp)).instance.exports;
    }
}
async function initialize(wasm, weights, wasmMvp) {
    engine = await instantiate(wasm, wasmMvp);
    return call(0, weights);
}
onmessage = async ({data}) => {
    try {
        if (data.initStream) {
            engine = await instantiate(data.wasm, data.wasmMvp);
            const ok = engine.alloc_model(data.totalBytes);
            if (!ok) postMessage({fatal: true, reason: "Not enough free RAM for 200M model."});
            else postMessage({streamAllocOk: true});
        } else if (data.streamChunk) {
            const bytes = new Uint8Array(data.buf);
            const ptr = engine.write_chunk(data.offset, bytes.byteLength);
            if (!ptr) throw Error("Chunk bounds error");
            new Uint8Array(engine.memory.buffer, ptr, bytes.byteLength).set(bytes);
            postMessage({chunkAck: data.offset + bytes.byteLength});
        } else if (data.finalizeStream) {
            postMessage(readResponse(engine.process(0)));
        } else if (data.wasm) {
            postMessage(await initialize(data.wasm, data.weights, data.wasmMvp));
        } else if (data.teach) {
            postMessage({teachTicket:data.teachTicket, ...call(3, encoder.encode(data.en + "\t" + data.mni))});
        } else {
            postMessage({ticket:data.ticket, ...call(data.noMemory ? 2 : 1, encoder.encode(data.input))});
        }
    } catch (e) {
        postMessage({fatal:true, reason: String(e?.message || e || "")});
    }
};
