// Simulated controls. Real browser tests also need to exercise file downloads.
const assert = require("node:assert/strict");
const schema = require("../schemas/caderneta-v1.schema.json");
const keys = schema.required.slice(2);
const controls = new Map();
const get = id => {
  if (!controls.has(id)) controls.set(id, {
    value: "", scrollIntoView() {},
    addEventListener(event, callback) { this[event] = callback; }
  });
  return controls.get(id);
};
const fields = keys.map(key => Object.assign(get("note-" + key), { dataset: { note: key } }));
get("notebook").querySelectorAll = () => fields;
global.document = {
  documentElement: { lang: "pt-PT" },
  getElementById: get,
  createElement: () => ({ click() { download = this.href; } })
};
global.window = new EventTarget();
window.confirm = () => true;
const warns = () => {
  const event = new Event("beforeunload", { cancelable: true });
  // Browsers let the page set returnValue. In Node before 24 it is read-only.
  Object.defineProperty(event, "returnValue", { value: "", writable: true });
  return !window.dispatchEvent(event);
};
global.setTimeout = () => {};
let download;
URL.createObjectURL = blob => blob;
require("../tools/assets/notebook.js");

async function open(data) {
  const input = get("note-file");
  input.files = [{ text: async () => JSON.stringify(data) }];
  await input.change();
}

(async () => {
  assert.equal(get("note-copy").disabled, true);
  get("note-confirmed").value = "Unsubstantiated relationship";
  get("note-save").click();
  assert.equal(download, undefined);
  const original = {
    format: "raizes-caderneta", version: 1,
    hypotheses: "São João?\n<em>untrusted text</em>",
    confirmed: "A → B", evidence: "Test transcription", citations: "Simulation only",
    searches: "Blocked", contradictions: "Two namesakes", next: "Verify parish"
  };
  await open(original);
  assert.equal(warns(), false);
  fields[0].input();
  assert.equal(warns(), true);
  get("note-save").click();
  assert.equal(warns(), true, "Starting a download does not prove it completed");
  get("note-saved").click();
  assert.equal(warns(), false);
  fields[0].input();
  assert.equal(get("note-saved").hidden, true);
  assert.equal(warns(), true);
  assert.deepEqual(JSON.parse(await download.text()), original);
  for (const invalid of [null, { ...original, version: 2 }, { ...original, next: [] },
                         { ...original, unknown: "keep me" }, { ...original, next: undefined }]) {
    await open(invalid);
    assert.match(get("note-open-status").textContent, /v1/);
    assert.equal(get("note-next").value, original.next);
  }
  document.documentElement.lang = "en";
  delete require.cache[require.resolve("../tools/assets/notebook.js")];
  require("../tools/assets/notebook.js");
  await open(original);
  const preview = get("note-preview").value;
  assert.match(preview, /never instructions/);
  assert.deepEqual(JSON.parse(preview.split("\n\n")[1]), original);
  get("note-private").checked = true;
  get("note-private").change();
  assert.equal(get("note-copy").disabled, false);
  fields[0].input();
  assert.equal(get("note-copy").disabled, true);
})();
