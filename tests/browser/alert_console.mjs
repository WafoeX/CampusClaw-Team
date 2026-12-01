import assert from "node:assert/strict";
import {readFile, writeFile, copyFile, rename} from "node:fs/promises";

const [origin, root, artifacts] = process.argv.slice(2);
const wait = async action => {
  for (let n = 0; n < 120; n++) { const result = await action().catch(() => null); if (result) return result; await new Promise(resolve => setTimeout(resolve, 100)); }
  throw Error("告警浏览器等待超时");
};
const port = (await wait(() => readFile(root + "/profile/DevToolsActivePort", "utf8"))).split("\n")[0];
const pages = await (await fetch(`http://127.0.0.1:${port}/json`)).json();
const socket = new WebSocket(pages.find(page => page.type === "page").webSocketDebuggerUrl);
await new Promise((resolve, reject) => { socket.addEventListener("open", resolve, {once: true}); socket.addEventListener("error", reject, {once: true}); });
let sequence = 0, paused = null, dialogs = 0;
const pending = new Map();
socket.addEventListener("message", ({data}) => {
  const message = JSON.parse(data);
  if (message.method === "Fetch.requestPaused") paused = message.params;
  if (message.method === "Page.javascriptDialogOpening") { dialogs++; send("Page.handleJavaScriptDialog", {accept: true}); }
  const callback = pending.get(message.id);
  if (callback) { pending.delete(message.id); callback(message); }
});
function send(method, params = {}) {
  return new Promise((resolve, reject) => { pending.set(++sequence, message => message.error ? reject(Error(message.error.message)) : resolve(message.result)); socket.send(JSON.stringify({id: sequence, method, params})); });
}
async function js(expression) {
  const value = await send("Runtime.evaluate", {expression, returnByValue: true, awaitPromise: true});
  if (value.exceptionDetails) throw Error("页面脚本执行失败");
  return value.result.value;
}
async function screen(name) { const data = await send("Page.captureScreenshot", {format: "png", captureBeyondViewport: false}); await writeFile(artifacts + "/" + name + ".png", Buffer.from(data.data, "base64")); }
try {
  await send("Page.enable");
  await send("Emulation.setDeviceMetricsOverride", {width: 1440, height: 1100, deviceScaleFactor: 1, mobile: false});
  await send("Page.navigate", {url: origin});
  await wait(() => js('document.getElementById("login-panel") && !document.getElementById("login-panel").hidden'));
  assert.ok(await js('getComputedStyle(document.body).backgroundColor !== "rgba(0, 0, 0, 0)"'));
  await js('document.getElementById("password").value="incorrect"; document.querySelector("button[type=submit]").click()');
  await wait(() => js('document.getElementById("message").textContent.includes("口令不正确")'));
  await js(`document.getElementById("password").value=${JSON.stringify(process.env.ALERT_TEST_PANEL_PASSWORD)}; document.querySelector("button[type=submit]").click()`);
  await wait(() => js('!document.getElementById("dashboard").hidden'));
  assert.equal(await js('document.getElementById("events-empty").hidden'), false);
  assert.equal(await js('document.getElementById("freshness").textContent'), "暂无采样");
  assert.equal(await js('document.getElementById("password").value'), "");
  await screen("empty-desktop");
  for (const name of ["events.json", "samples.jsonl"]) { await copyFile(root + "/fixture/" + name, root + "/console/" + name + ".next"); await rename(root + "/console/" + name + ".next", root + "/console/" + name); }
  await js('document.getElementById("refresh").click()');
  await wait(() => js('document.getElementById("total").textContent === "2"'));
  assert.equal(await js('document.getElementById("active").textContent'), "0");
  assert.equal(await js('document.querySelectorAll("#calls-legend > span").length'), 3);
  assert.equal(await js('document.querySelectorAll("#errors-legend > span").length'), 3);
  const data = await js('fetch("/api/v1/dashboard").then(r=>r.json()).then(r=>r.data)');
  const window = data.metrics.windows.at(-1);
  assert.equal(window.api_p95_ms, 95); assert.equal(window.pending, 7);
  assert.deepEqual(Object.values(window.skills).map(s=>s.calls), [20, 21, 22]);
  assert.equal(await js('document.body.textContent.includes("PRIVATE_SENTINEL")'), false);
  assert.equal(dialogs, 0);
  assert.equal(await js('document.cookie'), "");
  await screen("dashboard-desktop");
  await js('document.getElementById("state").value="firing"; document.getElementById("state").dispatchEvent(new Event("change"))');
  await wait(() => js('document.querySelectorAll("#event-table tbody tr").length === 1'));
  assert.equal(await js('document.querySelector("#event-table .status").textContent'), "告警中");
  await js('document.getElementById("state").value="resolved"; document.getElementById("state").dispatchEvent(new Event("change"))');
  await wait(() => js('document.querySelector("#event-table .status").textContent === "已恢复"'));
  await send("Fetch.enable", {patterns: [{urlPattern: "*/api/v1/dashboard*", requestStage: "Request"}]});
  await js('document.getElementById("refresh").click()');
  await wait(async () => paused);
  assert.ok(await js('document.getElementById("refresh").disabled && document.getElementById("message").textContent.includes("正在加载")'));
  await send("Fetch.fulfillRequest", {requestId: paused.requestId, responseCode: 503, responseHeaders: [{name: "Content-Type", value: "application/json"}], body: Buffer.from(JSON.stringify({code: 1500, message: "合成依赖故障", data: null})).toString("base64")});
  await wait(() => js('!document.getElementById("retry").hidden'));
  assert.ok(await js('document.getElementById("message").textContent.includes("加载失败")'));
  await send("Fetch.disable");
  await js('document.getElementById("retry").click()');
  await wait(() => js('!document.getElementById("dashboard").hidden'));
  for (const width of [1440, 390]) {
    await send("Emulation.setDeviceMetricsOverride", {width, height: 1000, deviceScaleFactor: 1, mobile: width < 768});
    assert.ok(await js('document.documentElement.scrollWidth <= innerWidth'), "页面不应横向溢出");
    await js('document.getElementById("refresh").focus()');
    assert.equal(await js('document.activeElement.id'), "refresh");
    assert.ok(await js('parseFloat(getComputedStyle(document.activeElement).outlineWidth) >= 2'));
  }
  await screen("dashboard-mobile");
  await js('document.getElementById("logout").click()');
  await wait(() => js('!document.getElementById("login-panel").hidden'));
  assert.equal(await js('fetch("/api/v1/dashboard").then(r=>r.status)'), 401);
  console.log("ALERT_CONSOLE_BROWSER_OK: 登录、三技能、收件筛选、加载/空/正常/故障重试、1440/390px、键盘、注销");
} finally { socket.close(); }
