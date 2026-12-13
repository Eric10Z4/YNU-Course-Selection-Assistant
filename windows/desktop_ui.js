// Progressive enhancement of the existing desktop controls. No API calls or credentials are stored here.
(() => {
  "use strict";
  const one = (selector, parent = document) => parent.querySelector(selector);
  const all = (selector, parent = document) => [...parent.querySelectorAll(selector)];
  const app = one(".app");
  if (!app || app.classList.contains("du-shell")) return;
  const left = one(".left", app), right = one(".right", app);
  const account = ["user", "pass", "batch"].map(id => one("#" + id).closest(".row"));
  const modes = all(".mode", left);
  const controls = one(".btns", left);
  const configSave = one('[onclick="saveCfg()"]', left);
  const primary = one("#btnStart"), footer = one(".foot", app), log = one("#logCard");
  const peak = one("#peakEn"), peakHint = one("#peakHint"), date = one("#startAt");
  const activeMode = () => one(".mode.on", left)?.dataset.mode;
  const query = one("#qbody"), targets = one("#gbody");
  if (!controls || !configSave || !modes.length || !peak || !date || !targets) return;

  const paths = {
    book: "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
    calendar: "M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2M3 10h18M8 3v4m8-4v4M8 15h1m4 0h1",
    help: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0 M9 9a3 3 0 1 1 5 2.25c-1.5 1-2 1.55-2 2.75m0 3h.01",
    account: "M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0M4 21c0-9 16-9 16 0",
    timing: "M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0M12 6v6l4 2",
    mode: "M3 7h3m5 0h10M3 17h10m5 0h3M11 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0M18 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 1 1 5 0",
    peak: "M2 12h5l3.5-9 4 18 3-9H22",
    email: "M4 5h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2M3 7l9 6 9-6",
    config: "M3 7q0-2 2-2h5l2.5 3H20q1 0 1 2v8q0 2-2 2H5q-2 0-2-2zM3 11h18",
    plus: "M12 4v16M4 12h16",
    search: "M17.5 10.5a7 7 0 1 1-14 0 7 7 0 0 1 14 0M16 16l5 5",
    terminal: "M4 5h16q2 0 2 2v10q0 2-2 2H4q-2 0-2-2V7q0-2 2-2M6 9l3 3-3 3M12 15h5",
    list: "M8 6h13M8 12h13M8 18h13M3 6h.01M3 12h.01M3 18h.01",
    arrow: "M6 9l6 6 6-6"
  };
  function node(tag, cls, text) {
    const el = document.createElement(tag);
    if (cls) el.className = cls;
    if (text) el.textContent = text;
    return el;
  }
  function icon(name) {
    const ns = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(ns, "svg");
    svg.setAttribute("class", "du-icon du-" + name);
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("aria-hidden", "true");
    const path = document.createElementNS(ns, "path");
    path.setAttribute("d", paths[name]);
    svg.append(path);
    return svg;
  }
  function button(text, cls, fn) {
    const el = node("button", cls, text);
    el.type = "button";
    el.addEventListener("click", fn);
    return el;
  }
  function observe(el, update, options = {childList: true}) {
    new MutationObserver(update).observe(el, options);
  }
  function keyboardButton(el) {
    el.tabIndex = 0;
    el.setAttribute("role", "button");
    el.addEventListener("keydown", event => {
      if (event.key === " " || event.key === "Enter") {
        event.preventDefault();
        el.click();
      }
    });
  }
  function field(name, input) {
    const label = node("label", "du-field", name);
    input.removeAttribute("style");
    label.append(input);
    return label;
  }

  app.classList.add("du-shell");
  const header = one(".head", app), title = one("h1", header);
  title.textContent = "YNU 选课助手";
  const logoUri = "__DESKTOP_LOGO__";
  if (logoUri.startsWith("data:image/")) {
    const logo = node("img", "du-logo");
    logo.alt = "";
    logo.src = logoUri;
    title.prepend(logo);
  }
  const nav = node("nav", "du-nav");
  const help = button("帮助与教程", "", () => window.openDesktopGuide());
  help.id = "desktopGuide";
  const navButtons = [...all("button", header), help];
  navButtons.forEach((el, i) => {
    el.removeAttribute("style");
    el.prepend(icon(["book", "calendar", "help"][i]));
    nav.append(el);
  });
  header.append(nav);

  // Move, rather than clone, the original inputs and their event handlers.
  const groups = {};
  function expand(key, open, reveal = false) {
    const {toggle, panel, group} = groups[key];
    toggle.setAttribute("aria-expanded", String(open));
    panel.hidden = !open;
    if (reveal) group.scrollIntoView({block: "nearest"});
  }
  function section(key, text, children, opened = true) {
    const group = node("section", "du-section"), row = node("div", "du-label");
    const toggle = button("", "du-toggle", () => expand(key, panel.hidden, panel.hidden));
    const panel = node("div", "du-panel"), brief = node("span", "du-brief");
    group.dataset.section = key;
    toggle.id = "desktop-" + key;
    panel.id = toggle.id + "-panel";
    toggle.setAttribute("aria-controls", panel.id);
    toggle.append(icon(key), node("span", "", text), brief, icon("arrow"));
    row.append(toggle);
    panel.append(...children);
    panel.addEventListener("keydown", e => {
      if (e.key === "Escape" && !e.defaultPrevented) {
        e.preventDefault();
        expand(key, false);
        toggle.focus();
      }
    });
    group.append(row, panel);
    groups[key] = {group, row, toggle, panel, brief};
    expand(key, opened);
    return group;
  }
  function reveal(key, control) {
    if (!groups[key]) return;
    expand(key, true, true);
    (control || groups[key].toggle).focus({preventScroll:true});
  }
  window.showDesktopSection = key => reveal(key);
  account.forEach((row, index) => {
    one("label", row).htmlFor = ["user", "pass", "batch"][index];
  });
  one("#user").placeholder = "请输入学号";
  one("#pass").placeholder = "请输入密码";
  one("#batch option").textContent = "请先获取批次";
  const first = section("account", "账号与批次", account);
  const now = button("立即开始", "", () => {
    date.value = "";
    scheduled = false;
    syncTiming();
  });
  const later = button("定时开始", "", () => {
    if (!date.value) {
      const local = new Date(Date.now() + 3600000);
      date.value = new Date(local.getTime() - local.getTimezoneOffset() * 60000).toISOString().slice(0,16);
    }
    scheduled = true;
    syncTiming();
    reveal("timing", date);
  });
  const timingButtons = node("div", "du-options");
  timingButtons.append(now, later);
  let scheduled = !!date.value;
  const dateField = field("本机日期和时间", date);
  const dateHint = node("div", "hint");
  dateHint.setAttribute("role", "alert");
  dateHint.id = "desktopTimeHint";
  date.setAttribute("aria-describedby", dateHint.id);
  const timing = section("timing", "开始时间", [timingButtons, dateField, dateHint]);
  const options = node("div", "du-options");
  const modeWords = {steady:"平稳", fast:"快速", turbo:"极速", custom:"自定义"};
  const hints = {
    steady:"每轮间隔 2 秒。",
    fast:"间隔 0.3 秒，默认模式。",
    turbo:"无固定间隔，请留意选课系统的限制。",
    custom:"请根据选课系统的要求设置。"
  };
  const custom = node("div", "du-grid");
  custom.append(field("每门课并发数", one("#csalvo")), field("间隔（秒）", one("#cinterval")));
  for (const key of Object.keys(modeWords)) {
    const el = modes.find(m => m.dataset.mode === key);
    el.textContent = modeWords[key];
    el.title = key + " · " + hints[key];
    keyboardButton(el);
    options.append(el);
  }
  const modeDesc = one("#modeDesc"), modeHint = one("#modeHint");
  const modeGroup = section("mode", "运行模式", [options, custom, modeDesc, modeHint]);

  const minutes = node("div", "du-grid");
  minutes.append(field("起始分钟", one("#peakStart")), field("结束分钟", one("#peakEnd")),
                 field("增强倍数", one("#peakMult")));
  const peakNote = node("p", "tip");
  const peakGroup = section("peak", "高峰增强", [minutes, peakHint, peakNote],
                            innerHeight >= 795 || peak.checked);
  peak.setAttribute("aria-label", "启用高峰增强");
  peak.setAttribute("role", "switch");
  peak.removeAttribute("style");
  groups.peak.row.append(peak);

  const email = one("#email"), auth = one("#eauth");
  email.placeholder = "完整 QQ 邮箱地址";
  auth.placeholder = "填写 SMTP 授权码";
  auth.autocomplete = "off";
  const mailRows = [email, auth].map(input => {
    const row = input.closest(".row");
    one("label", row).htmlFor = input.id;
    return row;
  });
  const authInfo = node("p", "tip", "登录 QQ 邮箱网页版，在设置中找到 POP3/SMTP 服务。开启后按提示生成授权码，填入上方。请勿填写邮箱登录密码。");
  authInfo.id = "desktopAuthNote";
  authInfo.hidden = true;
  const explain = button("如何获取授权码？", "du-link", () => {
    authInfo.hidden = !authInfo.hidden;
    explain.setAttribute("aria-expanded", String(!authInfo.hidden));
    explain.textContent = authInfo.hidden ? "如何获取授权码？" : "收起说明";
    if (!authInfo.hidden) groups.email.group.scrollIntoView({block:"nearest"});
  });
  explain.setAttribute("aria-expanded", "false");
  explain.setAttribute("aria-controls", authInfo.id);
  const mailFoot = node("div", "du-mailNote");
  const mailState = node("span");
  mailFoot.append(mailState, explain);
  const mail = section("email", "邮箱提醒", [...mailRows, mailFoot, authInfo]);
  const config = section("config", "配置管理", [controls,
    node("p", "tip", "新保存的配置不含密码和授权码。")]);
  left.replaceChildren(first, timing, modeGroup, peakGroup, mail, config);

  // Keep the summary synchronized with the original form, including loaded files.
  function syncTiming() {
    now.setAttribute("aria-pressed", String(!scheduled));
    later.setAttribute("aria-pressed", String(scheduled));
    dateField.hidden = !scheduled;
    const invalid = scheduled && (!date.value || !(Date.parse(date.value) > Date.now()));
    dateHint.textContent = invalid ? "请选择将来的时间，或切换为立即开始。" : "";
    date.setAttribute("aria-invalid", String(invalid));
    groups.timing.brief.textContent = invalid ? "待调整" :
      scheduled ? date.value.slice(5).replace("T", " ") : "立即开始";
    syncSummary();
    return !invalid;
  }
  function syncMode() {
    const key = activeMode();
    modes.forEach(el => el.setAttribute("aria-pressed", String(el.dataset.mode === key)));
    custom.hidden = key !== "custom";
    if (hints[key] && modeDesc.textContent !== hints[key]) modeDesc.textContent = hints[key];
    groups.mode.brief.textContent = modeWords[key] || "";
    syncSummary();
  }
  function syncPeak() {
    const from = one("#peakStart").value, to = one("#peakEnd").value;
    const range = from + "–" + to + " 分";
    groups.peak.brief.textContent = peakHint.hidden ? range : "待调整";
    peakNote.hidden = !peakHint.hidden;
    peakNote.textContent = (+from > +to ? "跨整点生效" : "每小时循环") +
      (peak.checked ? "，包含起止分钟。" : "，当前未启用。");
  }
  function syncMail() {
    const hasAddress = !!email.value.trim(), hasCode = !!auth.value.trim();
    mailState.textContent = hasAddress && hasCode ? "已填写" :
      hasAddress ? "请补充授权码" : hasCode ? "请补充邮箱" : "选课成功后通知";
    groups.email.brief.textContent = hasAddress || hasCode ? mailState.textContent : "可选";
  }
  function syncAccount() {
    const batch = one("#batch");
    batch.title = batch.selectedOptions[0]?.textContent || "";
    groups.account.brief.textContent = batch.title.split(" [")[0];
  }
  function syncAll() {
    scheduled = !!date.value;
    syncTiming(); syncMode(); syncPeak(); syncMail(); syncAccount();
  }

  // Existing header controls and course tables keep their native handlers.
  const tabs = all(".tab", right);
  const count = node("span", "du-count");
  const manual = button("手动添加", "du-link", () => {
    tabs[1].click();
    one("#mName").focus();
  });
  manual.prepend(icon("plus"));
  one(".tabs", right).append(manual);
  tabs[1].append(count);
  function syncTabs() {
    tabs.forEach(tab => tab.setAttribute("aria-pressed", String(tab.classList.contains("on"))));
    manual.hidden = tabs[1].classList.contains("on");
  }
  tabs.forEach(tab => {
    keyboardButton(tab);
    tab.addEventListener("click", syncTabs);
  });
  const qstatus = one("#qstatus"), action = one(".act", right);
  const queryTip = one(".tip", action), add = one("button", action);
  queryTip.textContent = "已满或时间冲突的教学班也可加入。";
  action.prepend(qstatus);
  action.append(add);
  const search = node("label", "du-searchBox");
  const keyword = one("#qkw");
  keyword.placeholder = "搜索课程名称";
  keyword.before(search);
  search.append(icon("search"), keyword);
  keyword.addEventListener("keydown", e => {
    if (e.key === "Enter" && !e.isComposing) one('[onclick="doQuery()"]').click();
  });
  const filterLabels = all(".qbar .chk");
  filterLabels[0].lastChild.textContent = "仅有余量";
  filterLabels[1].lastChild.textContent = "显示已选";
  for (const [id, label] of Object.entries({
    qcat:"课程类型", qkw:"搜索课程名称", mName:"课程备注", mId:"教学班 ID", mType:"课程类型", mBatch:"指定批次"
  })) one("#"+id).setAttribute("aria-label", label);

  function emptyState(tbody, symbol, heading, detail) {
    const empty = node("div", "du-empty");
    empty.append(icon(symbol), node("strong", "", heading), node("span", "", detail));
    tbody.closest(".tablewrap").append(empty);
    return empty;
  }
  const emptyQuery = emptyState(query, "search", "查询课程", "填写账号并获取批次，选择课程类型后点「查询」。");
  const emptyTargets = emptyState(targets, "list", "抢课列表为空", "从课程查询加入教学班，或在下方手动添加。");
  function syncQuery() {
    emptyQuery.hidden = !!query.rows.length;
    if (!emptyQuery.hidden) {
      const searched = !!qstatus.textContent;
      one("strong", emptyQuery).textContent = !searched ? "查询课程" :
        qstatus.textContent.includes("查询中") ? "正在查询课程" :
        qstatus.textContent.includes("失败") ? "查询未完成" : "没有匹配的课程";
      one("span", emptyQuery).textContent = !searched ? "填写账号并获取批次，选择课程类型后点「查询」。" :
        qstatus.textContent.includes("查询中") ? "" : "请检查下方提示，或调整查询条件。";
    }
    queryTip.hidden = !!qstatus.textContent || !query.rows.length;
    const picked = all("input:checked", query).length;
    add.textContent = "加入抢课列表" + (picked ? " · " + picked : "");
    add.disabled = !picked;
    for (const tr of query.rows) {
      const box = one("input", tr);
      box?.setAttribute("aria-label", "选择" + tr.cells[1].textContent + " " + tr.cells[2].textContent);
      const duplicate = one(".tag.sel + .tag", tr);
      if (duplicate?.textContent === "可选") duplicate.hidden = true;
      const conflict = one(".tag.clk", tr);
      if (conflict && !conflict.hasAttribute("role")) keyboardButton(conflict);
    }
  }
  query.addEventListener("change", syncQuery);
  query.addEventListener("click", e => {
    if (!e.target.closest("input,button,.tag.clk") && !window.getSelection()?.toString()) {
      one("input", e.target.closest("tr") || e.target)?.click();
    }
  });
  const state = one("#status");
  state.removeAttribute("style");
  state.setAttribute("role", "status");
  const summary = node("div", "du-summary");
  const detail = node("span", "du-detail");
  summary.append(state, detail);
  footer.prepend(summary);
  footer.append(primary);
  right.insertBefore(footer, log);
  one(".logtop .bar").replaceWith(icon("terminal"));
  one("#logbox").setAttribute("tabindex", "0");
  one("#logbox").setAttribute("aria-label", "实时日志");
  function syncSummary() {
    count.textContent = targets.rows.length;
    emptyTargets.hidden = !!targets.rows.length;
    detail.textContent = [targets.rows.length + " 个教学班", groups.timing.brief.textContent,
                          modeWords[activeMode()]].filter(Boolean).join(" · ");
  }
  function syncTargets() {
    syncSummary();
    for (const tr of targets.rows) {
      const del = one(".del", tr), status = one(".st", tr);
      if (del && !del.hasAttribute("role")) {
        keyboardButton(del);
        del.setAttribute("aria-label", "移除 " + tr.dataset.name + " " + tr.dataset.id);
      }
      if (status) status.dataset.tone = /成功|已确认/.test(status.textContent) ? "success" :
        /待核对|暂停|核对中/.test(status.textContent) ? "warning" : "";
    }
  }

  date.addEventListener("input", syncTiming);
  left.addEventListener("change", syncAccount);
  email.addEventListener("input", syncMail);
  auth.addEventListener("input", syncMail);
  options.addEventListener("click", () => {
    syncMode();
    if (!custom.hidden) groups.mode.group.scrollIntoView({block:"nearest"});
  });
  peak.addEventListener("change", () => {
    if (peak.checked) expand("peak", true, true);
    syncPeak();
  });
  minutes.addEventListener("input", syncPeak);
  const originalLoad = window.loadCfg;
  window.loadCfg = async function(...args) {
    const result = await originalLoad.apply(this, args);
    syncAll();
    if (!peakHint.hidden) reveal("peak", one("input.bad", minutes));
    else if (date.getAttribute("aria-invalid") === "true") reveal("timing", date);
    return result;
  };
  function revealInvalidPeak() {
    if (peak.checked && !peakHint.hidden) reveal("peak", one("input.bad", minutes));
  }
  configSave.addEventListener("click", revealInvalidPeak, true);
  primary.addEventListener("click", e => {
    if (!syncTiming()) {
      e.preventDefault();
      e.stopImmediatePropagation();
      reveal("timing", date);
    } else if (!peakHint.hidden && peak.checked) revealInvalidPeak();
    else if (!custom.hidden && modeHint.textContent) reveal("mode", one("input.bad", custom));
    else if (!one("#user").value.trim() || !one("#pass").value) expand("account", true, true);
  }, true);
  observe(one("#batch"), syncAccount);
  observe(peakHint, syncPeak);
  observe(targets, syncTargets, {childList:true, subtree:true});
  observe(query, syncQuery);
  observe(qstatus, syncQuery);
  syncAll(); syncTargets(); syncQuery(); syncTabs();
})();
