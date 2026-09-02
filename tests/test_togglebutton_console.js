/**
 * Regression for executablebooks/sphinx-togglebutton#56:
 * initToggleItems must not write to the console unless a debug flag is on.
 */
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const path = require("path");
const vm = require("vm");

const JS_PATH = path.join(
  __dirname,
  "..",
  "sphinx_togglebutton",
  "_static",
  "togglebutton.js"
);

function loadTogglebutton({ togglebuttonDebug } = {}) {
  const logs = [];
  const sandbox = {
    console: {
      log: (...args) => {
        logs.push(args);
      },
    },
    document: {
      // Stay in "loading" so DOMContentLoaded hooks are not flushed on import.
      readyState: "loading",
      querySelectorAll: () => [],
      addEventListener: () => {},
      getElementById: () => null,
    },
    window: {
      addEventListener: () => {},
    },
    CSS: { escape: (s) => s },
    togglebuttonSelector: ".toggle",
    toggleHintShow: "Click to show",
    toggleHintHide: "Click to hide",
    toggleOpenOnPrint: "false",
  };
  if (togglebuttonDebug !== undefined) {
    sandbox.togglebuttonDebug = togglebuttonDebug;
  }
  vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync(JS_PATH, "utf8"), sandbox);
  return { sandbox, logs };
}

test("initToggleItems does not log to the console by default", () => {
  const { sandbox, logs } = loadTogglebutton();
  sandbox.initToggleItems();
  assert.equal(
    logs.length,
    0,
    `unconditional console.log: ${JSON.stringify(logs)}`
  );
});

test("initToggleItems logs when togglebuttonDebug is enabled", () => {
  const { sandbox, logs } = loadTogglebutton({ togglebuttonDebug: true });
  sandbox.initToggleItems();
  assert.equal(logs.length, 1);
  assert.match(String(logs[0]), /\[togglebutton\]: Adding toggle buttons to 0 items/);
});
