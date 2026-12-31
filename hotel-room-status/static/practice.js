"use strict";

// 只消费 Python 生成的合成快照。这里不读登录态，也不调用写接口。
const hotelPractice = (() => {
    const staff = ["客房一组", "客房二组"];
    const labels = {CLEANING:"待清扫", INSPECTION:"待查房", REPAIR:"待复查",
        EXPIRED:"快照过期", INVALID_TIME:"时间异常"};
    function brief(codes) {
        if (!codes.length) return "记录齐全";
        if (codes.length > 1) return codes.length + " 项待核实";
        return labels[codes[0]] || "待核实";
    }
    const states = {review: "前台核对", assigned: "等待接手", stale: "需重新核对", done: "已接手"};
    const log = [];
    let active, feedback = "";

    function record(action, message) {
        log.push({time: new Date().toISOString(), room: active.room, version: active.version,
            action, result: message, state: states[active.stage]});
    }

    function select(item) {
        active = {room: item.room, version: item.version, receiver: staff[0],
            actor: staff[0], stage: "review", checked: false, notice: ""};
        record("查看核对单", item.reasons.join("；") || "记录齐全，仍需人工决定");
    }

    function download() {
        const data = {project: "酒店房态与入住协同", scope: "公开合成样例 · 浏览器演练",
            exported: new Date().toISOString(), url: location.origin + location.pathname,
            events: log, feedback: feedback.trim()};
        const file = URL.createObjectURL(new Blob([JSON.stringify(data, null, 2)], {type:"application/json"}));
        const link = document.createElement("a");
        link.href = file;
        link.download = "酒店交接演练-" + Date.now() + ".json";
        link.click();
        setTimeout(() => URL.revokeObjectURL(file), 1000);
    }

    function choice(title, key) {
        const control = el("select");
        control.id = "practice-" + key;
        for (const name of staff) control.append(new Option(name, name));
        control.value = active[key];
        control.onchange = () => { active[key] = control.value; };
        return put(el("label", title), control);
    }

    function mount(root, data, room) {
        const items = data.cases;
        if (!items.length || !items.every(item => item.handoff?.tasks?.length && Array.isArray(item.codes))) {
            root.replaceChildren(panel("样例需要更新", el("p", "请刷新页面，加载最新的交接样例。")));
            return;
        }
        if (!active || room || !items.some(c => c.room === active.room)) {
            select(items.find(c => c.room === room) || items[0]);
        }
        // app.js 会移动容器中的节点，后续更新固定在此子树中。
        const shell = el("section", "", "practice");
        root.replaceChildren(shell);

        function draw(focus = false) {
            const item = items.find(c => c.room === active.room);
            const stage = active.stage;
            const rooms = el("div", "", "practice-rooms");
            rooms.setAttribute("aria-label", "演练房间");
            items.forEach(c => {
                const tab = button(c.room + " 房", () => {
                    if (c.room !== active.room) { select(c); draw(true); }
                }, "practice-tab");
                tab.append(el("small", brief(c.codes)));
                tab.setAttribute("aria-pressed", String(c.room === active.room));
                rooms.append(tab);
            });
            const summary = put(el("div", "", "practice-heading"),
                el("h2", item.room + " 房 · 核对清单"),
                el("span", "快照 v" + active.version, "badge"));
            const checklist = put(el("section", "", "panel"), summary);
            const lines = el("ul", "", "practice-list");
            for (const job of item.handoff.tasks) lines.append(el("li", job));
            put(checklist, el("p", item.reasons.join("。") || "登记齐全，仍需现场人员决定是否交付。"),
                lines, el("p", item.handoff.notice, "hint"));
            const references = el("details", "", "practice-details");
            put(references, el("summary", "查看规则原文"), sources(data.knowledge));
            checklist.append(references);

            const action = panel(states[stage]);
            const status = el("p", active.notice, "practice-status");
            status.id = "practice-status";
            status.setAttribute("role", "status");
            status.tabIndex = -1;
            status.hidden = !active.notice;
            action.append(status);
            function update(event, message, next) {
                active.notice = message;
                active.stage = next;
                record(event, message);
                draw(true);
            }
            if (stage === "review") {
                const check = el("input");
                check.id = "practice-check";
                check.type = "checkbox";
                check.checked = active.checked;
                check.onchange = () => { active.checked = check.checked; };
                put(action, choice("指定接手人", "receiver"),
                    put(el("label", "", "practice-consent"), check, el("span", "我已核对本房待办和快照版本")),
                    button("确认分派", () => {
                        if (!active.checked) return update("分派被拦截", "请先勾选核对确认，再分派待办。", "review");
                        active.actor = active.receiver;
                        active.assignedVersion = active.version;
                        update("前台分派", "已分派给" + active.receiver + "，等待对方确认。", "assigned");
                    }, "primary"));
            } else if (stage === "assigned") {
                put(action, choice("切换模拟接手人", "actor"),
                    button("确认接手", () => {
                        if (active.actor !== active.receiver) {
                            return update(active.actor + "尝试接手", "接手人不符，只有" + active.receiver + "可以确认。", "assigned");
                        }
                        update("确认接手", active.actor + "已接手 " + active.room + " 房待办，入住仍需人工决定。", "done");
                    }, "primary"),
                    button("模拟房态更新", () => {
                        active.version++;
                        update("快照更新", "快照已更新到 v" + active.version + "，原分派 v" + active.assignedVersion +
                            " 已失效。请前台重新核对。", "stale");
                    }, "secondary"));
            } else if (stage === "stale") {
                action.append(button("重新核对", () => {
                    active.checked = false;
                    update("重新核对", "已加载 v" + active.version + "。模拟更新只改变版本，请检查待办后再次分派。", "review");
                }, "primary"));
            } else {
                action.append(button("重新演练本房", () => { select(item); draw(true); }));
            }
            const history = el("ol", "", "practice-log");
            for (const event of log.slice(-4).reverse()) {
                const t = new Date(event.time).toLocaleTimeString("zh-CN",{hour12:false});
                const row = put(el("li"), el("time", t), el("strong", event.room + " · " + event.action), el("span", event.result));
                history.append(row);
            }
            const note = field("practice-feedback", "实测反馈（可选）", "textarea");
            note.input.maxLength = 600;
            note.input.placeholder = "写下操作、观察到的现象和建议。请勿填写账号、密码或住客信息。";
            note.input.value = feedback;
            note.input.oninput = () => { feedback = note.input.value; };
            const output = panel("操作记录", history, note.box,
                button("下载演练记录", download, "secondary"),
                el("p", "显示最近 4 条，下载包含本页全部 " + log.length + " 条和反馈。内容只在本页保存，刷新即清空。", "hint"));
            shell.replaceChildren(rooms, put(el("div", "", "practice-grid"), checklist, action), output);
            if (focus) (active.notice ? status : rooms.querySelector('[aria-pressed="true"]')).focus({preventScroll:true});
        }
        draw();
    }
    return {mount};
})();
