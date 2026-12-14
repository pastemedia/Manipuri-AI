// Every checkpoint atomically saves the output fragment and the next offset.
// A revision check prevents a second window from appending to an obsolete job.
let database;
function openJournal() {
    return new Promise((resolve, reject) => {
        const req = indexedDB.open("mayek-local-v1", 1);
        req.onupgradeneeded = () => req.result.createObjectStore("journal");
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
