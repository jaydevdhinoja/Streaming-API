const assert = require("node:assert/strict");
const fs = require("node:fs");
const test = require("node:test");
const vm = require("node:vm");

test("displays SSE data before the response completes", async () => {
  const elements = {};
  for (const id of ["apiKey", "message", "normalButton", "streamButton", "output", "status"]) {
    elements[id] = {
      value: "",
      textContent: "",
      addEventListener(_event, listener) {
        this.listener = listener;
      },
    };
  }
  elements.apiKey.value = "key";
  elements.message.value = "completed";

  let sendChunk;
  const stream = new ReadableStream({
    start(controller) {
      sendChunk = controller;
    },
  });
  const context = {
    document: { getElementById: (id) => elements[id] },
    fetch: async () => ({ ok: true, body: stream }),
    console,
    TextDecoder,
  };
  vm.runInNewContext(fs.readFileSync("static/app.js", "utf8"), context);

  const request = elements.streamButton.listener();
  const encoder = new TextEncoder();
  sendChunk.enqueue(encoder.encode("data: complet"));
  sendChunk.enqueue(encoder.encode("ed\n\n"));
  await new Promise((resolve) => setImmediate(resolve));
  assert.equal(elements.output.textContent, "completed ");
  assert.equal(elements.status.textContent, "Streaming...");

  sendChunk.enqueue(encoder.encode("data: End of streaming response.\n\n"));
  sendChunk.close();
  await request;
  assert.equal(elements.output.textContent, "completed End of streaming response. ");
  assert.equal(elements.status.textContent, "Completed");
});
