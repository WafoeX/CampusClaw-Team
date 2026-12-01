"use strict";
const $ = id => document.getElementById(id);
const colors = ["#4438b8", "#137765", "#aa4a22", "#9b3471", "#2262a4"];
let loading = false;
let signedIn = false;
const time = value => value ? new Date(value).toLocaleString("zh-CN", {hour12: false}) : "暂无";
const number = value => value === null || value === undefined ? "缺样" : Number(value.toFixed(2)).toLocaleString("zh-CN");
function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}
async function api(path, options = {}) {
  const response = await fetch(path, {cache: "no-store", signal: AbortSignal.timeout(8000), ...options,
    headers: {"Content-Type": "application/json", "X-CampusClaw-Request": "same-origin", ...options.headers}});
  const result = await response.json();
  if (!response.ok || result.code) throw Object.assign(Error(result.message || "加载失败，请重试"), {status: response.status});
  return result.data;
}
function message(text, error = false) { $("message").textContent = text; $("message").classList.toggle("error", error); }
function showLogin() { signedIn = false; $("login-panel").hidden = false; $("dashboard").hidden = true; $("logout").hidden = true; }
function svg(tag, attributes = {}) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  Object.entries(attributes).forEach(([key, value]) => node.setAttribute(key, value));
  return node;
}
function chart(id, series, windows, suffix = "") {
  const area = $(id + "-chart"), legend = $(id + "-legend");
  area.replaceChildren(); legend.replaceChildren();
  if (!series.some(row => row.values.some(value => value !== null))) { area.append(el("p", "暂无时间窗采样")); return; }
  const graphic = svg("svg", {viewBox: "0 0 400 160", role: "img", "aria-label": "各窗口趋势，详细数值见下方表格"});
  const max = Math.max(1, ...series.flatMap(row => row.values.filter(value => value !== null)));
  for (let i = 0; i < 3; i++) {
    const y = 16 + i * 54;
    graphic.append(svg("line", {x1: 40, x2: 390, y1: y, y2: y, class: "gridline"}));
    const text = svg("text", {x: 32, y: y + 4, "text-anchor": "end"});
    text.textContent = number(max * (2 - i) / 2); graphic.append(text);
  }
  series.forEach((row, index) => {
    const color = colors[index % colors.length];
    let points = [];
    function flush() { if (points.length) graphic.append(svg("polyline", {points: points.join(" "), fill: "none", stroke: color, "stroke-width": 2.5, "stroke-linejoin": "round"})); points = []; }
    row.values.forEach((value, index) => {
      if (value === null) { flush(); return; }
      const x = 40 + index * 350 / Math.max(1, windows.length - 1), y = 124 - value / max * 108;
      points.push(`${x},${y}`); graphic.append(svg("circle", {cx: x, cy: y, r: 2.5, fill: color}));
    });
    flush();
    const marker = svg("svg", {viewBox: "0 0 12 12", "aria-hidden": true});
    marker.append(svg("circle", {cx: 6, cy: 6, r: 4, fill: color}));
    const label = el("span"); label.append(marker, document.createTextNode(row.label + suffix)); legend.append(label);
  });
  [0, windows.length - 1].forEach((index, order) => {
    const text = svg("text", {x: order ? 390 : 40, y: 150, "text-anchor": order ? "end" : "start"});
    text.textContent = new Date(windows[index].start).toLocaleTimeString("zh-CN", {hour: "2-digit", minute: "2-digit", hour12: false});
    graphic.append(text);
  });
  area.append(graphic);
}
function table(headers, rows) {
  const node = el("table"), head = el("thead"), headRow = el("tr"), body = el("tbody");
  headers.forEach(text => { const cell = el("th", text); cell.scope = "col"; headRow.append(cell); });
  head.append(headRow);
  rows.forEach(row => { const tr = el("tr"); row.forEach(value => { const cell = el("td"); cell.append(value instanceof Node ? value : document.createTextNode(String(value))); tr.append(cell); }); body.append(tr); });
  node.append(head, body); return node;
}
function render(data) {
  signedIn = true; $("login-panel").hidden = true; $("dashboard").hidden = false; $("logout").hidden = false;
  $("owner").textContent = data.owner;
  $("version").replaceChildren(...(data.versions.length ? data.versions : [""]).map(value => { const option = el("option", value ? value.slice(0, 12) + " · 候选" : "暂无候选"); option.value = value; option.title = value; option.selected = value === data.version; return option; }));
  $("active").textContent = data.total ? data.active : "—";
  $("active").closest("article").classList.toggle("warning", data.active > 0);
  $("active-note").textContent = data.total ? data.active ? "需要负责人关注" : "已收告警均已恢复" : "尚无事件，无法判断";
  $("total").textContent = data.total;
  const latest = data.events[0];
  $("delivery").textContent = latest ? number(Math.max(0, (Date.parse(latest.receipt.received_at) - Date.parse(latest.event.at)) / 1000)) + "s" : "—";
  const fresh = data.sampled_at && Date.parse(data.now) - Date.parse(data.sampled_at) <= 300000;
  $("freshness").textContent = data.sampled_at ? fresh ? "有近期采样" : "采样已过期" : "暂无采样";
  $("sampled-at").textContent = time(data.sampled_at);
  const windows = data.metrics.windows, skills = data.metrics.skills.filter(value => value !== "未采样");
  const name = skill => `技能 ${skill.slice(0, 4)}…${skill.slice(-6)}`;
  chart("calls", skills.map(skill => ({label: name(skill), values: windows.map(w => w.skills[skill].calls || null)})), windows);
  chart("errors", skills.map(skill => ({label: name(skill), values: windows.map(w => w.skills[skill].error_percent)})), windows, " (%)");
  chart("latency", [{label: "P95 · ms", values: windows.map(w => w.api_p95_ms)}], windows);
  chart("queue", [{label: "待处理任务", values: windows.map(w => w.pending)}], windows);
  $("metric-table").replaceChildren(table(["窗口开始", "技能", "调用量", "失败", "错误率", "接口 P95 / ms", "待处理"], windows.flatMap(w => (skills.length ? skills : ["未采样"]).map(skill => [time(w.start), skill, w.skills[skill].calls, w.skills[skill].failed, number(w.skills[skill].error_percent), number(w.api_p95_ms), number(w.pending)]))));
  $("events-empty").hidden = data.events.length > 0;
  $("event-count").textContent = `已显示 ${data.events.length} 条 · 最多 100 条`;
  $("event-table").replaceChildren();
  if (data.events.length) $("event-table").append(table(["状态", "技能", "触发时间", "首次收件", "事件标识"], data.events.map(({event, receipt}) => {
    const badge = el("span", event.state === "firing" ? "告警中" : "已恢复", "status " + event.state);
    const skill = el("span", name(event.skill_id)); skill.title = event.skill_id;
    const identity = el("span", event.event_id.slice(0, 12)); identity.title = event.event_id;
    return [badge, skill, time(event.at), time(receipt.received_at), identity];
  })));
  $("updated").textContent = "刷新于 " + time(data.now);
}
async function refresh() {
  if (loading) return;
  loading = true; $("refresh").disabled = true; $("retry").hidden = true;
  message("正在加载告警与指标…");
  const query = new URLSearchParams();
  if ($("version").value) query.set("version", $("version").value);
  if ($("state").value) query.set("state", $("state").value);
  try { render(await api("/api/v1/dashboard?" + query)); message("已连接本机收件端；指标以采样时间为准。"); }
  catch (error) {
    if (error.status === 401) { showLogin(); message("请登录后查看告警与指标。"); }
    else { $("dashboard").hidden = true; message("告警与指标加载失败。" + (error.name === "TimeoutError" ? "请求超时，请重试。" : error.message), true); $("retry").hidden = false; }
  } finally { loading = false; $("refresh").disabled = false; }
}
$("login-form").addEventListener("submit", async event => {
  event.preventDefault(); const button = event.submitter; button.disabled = true; message("正在登录…");
  try { await api("/api/v1/sessions", {method: "POST", body: JSON.stringify({password: $("password").value})}); $("password").value = ""; await refresh(); }
  catch (error) { $("password").value = ""; message(error.message, true); $("password").focus(); }
  finally { button.disabled = false; }
});
$("logout").addEventListener("click", async () => {
  try { await api("/api/v1/sessions/current", {method: "DELETE"}); showLogin(); message("已退出登录。"); $("password").focus(); }
  catch (error) { message(error.message, true); }
});
["refresh", "retry"].forEach(id => $(id).addEventListener("click", refresh));
["version", "state"].forEach(id => $(id).addEventListener("change", refresh));
setInterval(() => { if (signedIn && $("auto").checked && !document.hidden) refresh(); }, 15000);
refresh();
