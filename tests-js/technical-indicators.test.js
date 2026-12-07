"use strict";
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const html = fs.readFileSync(path.join(__dirname, "..", "index.html"), "utf8");
const match = html.match(/const useAdjusted=(.*?);/);
assert.ok(match, "calcTechnical must define the adjusted-close eligibility guard");

const useAdjusted = (rows, eventHistoryCompleteness = "certified") => vm.runInNewContext(match[1], {rows, eventHistoryCompleteness});

test("missing adjusted_close values must fall back to raw close prices", () => {
  assert.equal(useAdjusted([{adjusted_close: null}, {adjusted_close: null}]), false);
  assert.equal(useAdjusted([{adjusted_close: undefined}, {adjusted_close: 12}]), false);
  assert.equal(useAdjusted([{adjusted_close: ""}, {adjusted_close: 12}]), false);
});

test("only complete positive finite adjusted-close series may be used", () => {
  assert.equal(useAdjusted([{adjusted_close: 12}, {adjusted_close: 13.5}]), true);
  assert.equal(useAdjusted([{adjusted_close: 0}, {adjusted_close: 13.5}]), false);
  assert.equal(useAdjusted([{adjusted_close: "NaN"}, {adjusted_close: 13.5}]), false);
});

test("partial corporate-action event coverage cannot authorize adjusted prices", () => {
  assert.equal(useAdjusted([{adjusted_close: 12}, {adjusted_close: 13.5}], "not_certified"), false);
  assert.equal(useAdjusted([{adjusted_close: 12}, {adjusted_close: 13.5}], "partial"), false);
});
