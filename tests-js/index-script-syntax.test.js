const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

test("index.html inline JavaScript parses without syntax errors", () => {
  const html = fs.readFileSync("index.html", "utf8");
  const start = html.indexOf("<script>");
  const end = html.indexOf("</script>", start + 8);
  assert.ok(start >= 0 && end > start, "expected an inline script block");
  const script = html.slice(start + 8, end);
  assert.doesNotThrow(
    () => new vm.Script(script, {filename: "index.html:inline-script"}),
    "homepage inline JavaScript should parse"
  );
});
