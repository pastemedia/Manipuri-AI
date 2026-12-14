const {test} = require("node:test");
const assert = require("node:assert/strict");
const {section,resumeState} = require("../ui/sections");

function split(text, max) {
    let parts = [], pos = 0;
    while (pos < text.length) {
        const s = section(text, pos, max);
        assert.ok(s.next > pos);
        assert.equal(s.prefix + s.input + s.suffix, text.slice(pos,s.next));
        assert.ok(s.input.isWellFormed());
        parts.push(s.input);
        pos = s.next;
    }
    assert.equal(pos, text.length);
    return parts;
}

test("sentence boundaries, decimals, titles and newlines", () => {
    assert.deepEqual(split(" Dr. Smith paid 2.30.  Why?\n\nHello!\r\n End"),
        ["Dr. Smith paid 2.30.", "Why?", "Hello!", "End"]);
});
test("no fixed word cap and no dropped text", () => {
    assert.ok(split("word ".repeat(100000)).length > 500);
    assert.ok(split("a" + "🙂".repeat(2000), 32).length > 120);
    assert.deepEqual(split("    \n\t"), [""]);
});
test("do not auto-restart a paused job or mix model versions", () => {
    assert.equal(resumeState(null,"x"),"empty");
    assert.equal(resumeState({model:"x",running:true},"x"),"resume");
    assert.equal(resumeState({model:"x",running:false},"x"),"paused");
    assert.equal(resumeState({model:"x",running:true},"y"),"changed");
});
