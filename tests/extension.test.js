const assert = require("node:assert/strict");
const { createHash, createPublicKey } = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const vm = require("node:vm");
const manifest = require("../extension/manifest.json");

function loadWorker() {
  const state = { menus: [], calls: [], reply: { ok: true } };
  const chrome = {
    runtime: {
      onInstalled: { addListener(fn) { state.install = fn; } },
      getManifest: () => manifest,
      async sendNativeMessage(name, message) {
        state.calls.push([name, message.url]);
        if (state.reply instanceof Error) throw state.reply;
        return state.reply;
      },
    },
    contextMenus: {
      removeAll(done) { state.menus.length = 0; done(); },
      create(menu) { state.menus.push(structuredClone(menu)); },
      onClicked: { addListener(fn) { state.click = fn; } },
    },
    action: {
      setBadgeText({ text }) { state.badge = text; },
      setTitle({ title }) { state.title = title; },
    },
  };
  const worker = path.join(__dirname, "../extension", manifest.background.service_worker);
  vm.runInNewContext(fs.readFileSync(worker, "utf8"), { chrome, URL });
  return state;
}

test("MV3, minimal permissions and correctly sized PNGs", () => {
  assert.equal(manifest.manifest_version, 3);
  assert.deepEqual(manifest.permissions, ["contextMenus", "nativeMessaging"]);
  assert.equal(manifest.host_permissions, undefined);
  for (const [size, file] of Object.entries(manifest.icons)) {
    const png = fs.readFileSync(path.join(__dirname, "../extension", file));
    assert.equal(png.toString("ascii", 1, 4), "PNG");
    assert.equal(png.readUInt32BE(16), Number(size));
    assert.equal(png.readUInt32BE(20), Number(size));
  }
});

test("the installer trusts the ID derived from the extension public key", () => {
  const key = Buffer.from(manifest.key, "base64");
  createPublicKey({ key, format: "der", type: "spki" });
  const id = createHash("sha256").update(key).digest("hex").slice(0, 32)
    .replace(/./g, digit => "abcdefghijklmnop"[parseInt(digit, 16)]);
  const script = fs.readFileSync(path.join(__dirname, "../native/installer.py"), "utf8");
  assert.ok(script.includes('EXTENSION_ID = "' + id + '"'));
});

test("Explorer shows only the two setup launchers at the top level", () => {
  const root = path.join(__dirname, "..");
  const launchers = fs.readdirSync(root).filter(name => /\.(cmd|ps1)$/i.test(name));
  assert.deepEqual(launchers.sort(), ["Setup.cmd", "Uninstall.cmd"]);
  for (const name of launchers) {
    const script = fs.readFileSync(path.join(root, name), "utf8");
    assert.match(script, /"%~dp0native\\start\.cmd"/);
    assert.equal(script.includes(" --remove"), name === "Uninstall.cmd");
    assert.doesNotMatch(script, /powershell|\.ps1/i);
  }
  const launcher = fs.readFileSync(path.join(root, "native/start.cmd"), "utf8");
  assert.match(launcher, /"%~dp0setup\.py"/);
  assert.doesNotMatch(launcher, /powershell|\.ps1/i);
});

test("installs only the two web menu actions, including after updates", () => {
  const worker = loadWorker();
  worker.install();
  worker.install();
  const patterns = ["http://*/*", "https://*/*"];
  assert.deepEqual(worker.menus, [
    { id: "link", title: "Open in Brave", contexts: ["link"], targetUrlPatterns: patterns },
    { id: "page", title: "Open current page in Brave", contexts: ["page"], documentUrlPatterns: patterns },
  ]);
});

test("link and page clicks preserve the correct original URL", async () => {
  const worker = loadWorker();
  const linkUrl = "https://youtu.be/a?t=80&list=Q%2fa&id=1&id=+2#t=1m20s";
  const pageUrl = "http://example.org:80/?b=2&a=&c=3#fragment";
  await worker.click({ menuItemId: "link", linkUrl, pageUrl });
  await worker.click({ menuItemId: "page", linkUrl, pageUrl });
  assert.deepEqual(worker.calls, [
    ["com.open_in_brave.host", linkUrl],
    ["com.open_in_brave.host", pageUrl],
  ]);
});

test("invalid and missing targets never reach the host", async () => {
  const worker = loadWorker();
  for (const url of [undefined, 1, "file:///a", "javascript:alert(1)", "data:,x",
    "chrome://settings", " https://a", "https:///a", "https://", "http://a\n"]) {
    await worker.click({ menuItemId: "link", linkUrl: url, pageUrl: "http://example.org" });
    await worker.click({ menuItemId: "page", pageUrl: url });
  }
  await worker.click({ menuItemId: "other", pageUrl: "https://example.org/" });
  assert.deepEqual(worker.calls, []);
});

test("failures show a badge and the next successful request clears it", async () => {
  const worker = loadWorker();
  const info = { menuItemId: "page", pageUrl: "https://example.org/?private" };
  worker.reply = new Error("host not registered");
  await worker.click(info);
  assert.equal(worker.badge, "!");
  assert.match(worker.title, /Setup\.cmd/);
  worker.reply = { ok: false, error: "Brave missing" };
  await worker.click(info);
  assert.equal(worker.title, "Brave missing");
  worker.reply = { ok: true };
  await worker.click(info);
  assert.equal(worker.badge, "");
  assert.equal(worker.title, manifest.action.default_title);
});
