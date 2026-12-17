// Every checkpoint atomically saves the output fragment and the next offset.
// Also stores persistent on-device Personal Memory lessons (MayekLearn).
let database;
function openJournal() {
    return new Promise((resolve, reject) => {
        const req = indexedDB.open("mayek-local-v1", 2);
        req.onupgradeneeded = () => {
            const db = req.result;
            if (!db.objectStoreNames.contains("journal")) db.createObjectStore("journal");
            if (!db.objectStoreNames.contains("memory")) db.createObjectStore("memory", {keyPath: "norm"});
        };
        req.onsuccess = () => { database = req.result; resolve(); };
        req.onerror = () => reject(req.error);
    });
}
function journal(action, previous, next, fragment) {
    return new Promise((resolve, reject) => {
        const tx = database.transaction("journal", "readwrite");
        const store = tx.objectStore("journal");
        const req = store.get("job");
        let result = null;
        tx.oncomplete = () => resolve(result);
        tx.onabort = () => reject(tx.error || Error("Another window has changed the translation."));
        req.onsuccess = () => {
            const old = req.result;
            if (action === "open") {
                if (!old) return;
                const source = store.get("source"), pieces = store.getAll(IDBKeyRange.bound(0, Number.MAX_SAFE_INTEGER));
                pieces.onsuccess = () => {
                    result = {job:old, source:source.result, pieces:pieces.result};
                };
                return;
            }
            if (previous?.id !== old?.id || previous?.revision !== old?.revision) {
                tx.abort();
                return;
            }
            if (action === "clear" || action === "finish") {
                store.clear();
                return;
            }
            if (action === "begin") {
                store.clear();
                store.put(fragment, "source");
            } else if (action === "add") {
                store.add(fragment, previous.offset);
            }
            store.put(next, "job");
        };
    });
}
function memoryAll() {
    return new Promise((resolve) => {
        if (!database || !database.objectStoreNames.contains("memory")) return resolve([]);
        const tx = database.transaction("memory", "readonly");
        const req = tx.objectStore("memory").getAll();
        req.onsuccess = () => resolve(req.result || []);
        req.onerror = () => resolve([]);
    });
}
function memoryPut(en, mni) {
    return new Promise((resolve, reject) => {
        const norm = en.trim().replace(/\s+/g, " ").toLowerCase();
        const item = {norm, en: en.trim(), mni: mni.trim(), updated: new Date().toISOString()};
        const tx = database.transaction("memory", "readwrite");
        tx.objectStore("memory").put(item);
        tx.oncomplete = () => resolve(item);
        tx.onerror = () => reject(tx.error);
    });
}
function memoryDelete(norm) {
    return new Promise((resolve, reject) => {
        const tx = database.transaction("memory", "readwrite");
        tx.objectStore("memory").delete(norm);
        tx.oncomplete = () => resolve(true);
        tx.onerror = () => reject(tx.error);
    });
}
