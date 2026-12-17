let engine;
const encoder = new TextEncoder(), decoder = new TextDecoder();
function call(mode, data) {
    const ptr = engine.reserve(data.byteLength);
    if (!ptr) throw Error("Model too large.");
    new Uint8Array(engine.memory.buffer, ptr, data.length).set(data);
    const n = engine.process(mode);
    return JSON.parse(decoder.decode(new Uint8Array(engine.memory.buffer, engine.response(), n)));
}
async function initialize(wasm, weights) {
    engine = (await WebAssembly.instantiate(wasm)).instance.exports;
    return call(0, weights);
}
onmessage = async ({data}) => {
    try {
        if (data.wasm) postMessage(await initialize(data.wasm, data.weights));
        else if (data.teach) postMessage({teachTicket:data.teachTicket, ...call(3, encoder.encode(data.en + "\t" + data.mni))});
        else postMessage({ticket:data.ticket, ...call(data.noMemory ? 2 : 1, encoder.encode(data.input))});
    } catch (_) {
        postMessage({fatal:true});
    }
};
