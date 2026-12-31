"use strict";
// 只读访问 Pages。默认仅在本机临时提供静态站点，绝不挂载工作目录或 runtime。
const assert = require("node:assert/strict");
const http = require("node:http");
const fs = require("node:fs/promises");
const path = require("node:path");
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || "playwright");
const prefix = "/personalwebGQ/hotel-room-status/static/";
const files = {
    "index.html":"text/html", "practice.css":"text/css", "style.css":"text/css",
    "practice.js":"text/javascript", "app.js":"text/javascript",
    "public-demo.json":"application/json", "favicon.svg":"image/svg+xml"
};

async function serve() {
    const server = http.createServer(async (req, res) => {
        const url = new URL(req.url, "http://localhost");
        const key = url.pathname.slice(prefix.length);
        if (!url.pathname.startsWith(prefix) || !Object.hasOwn(files, key)) {
            res.writeHead(404).end();
            return;
        }
        try {
            const data = await fs.readFile(path.join(__dirname, "..", "static", key));
            res.writeHead(200, {"Content-Type": files[key] + "; charset=utf-8"}).end(data);
        } catch { res.writeHead(500).end(); }
    });
    await new Promise((ok, fail) => server.once("error", fail).listen(0, "127.0.0.1", ok));
    return server;
}

async function check(browser, url, width, height) {
    const page = await browser.newPage({viewport:{width, height}, locale:"zh-CN", acceptDownloads:true});
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    page.on("request", req => {
        if (req.method() !== "GET" || new URL(req.url()).pathname.startsWith("/api/")) errors.push(req.url());
    });
    page.on("response", r => { if (r.status() >= 400) errors.push(r.status() + " " + r.url()); });
    page.setDefaultTimeout(10000);
    const click = name => page.getByRole("button", {name, exact:true}).click();
    const room = n => page.locator(".practice-tab").filter({hasText:String(n)}).click();
    const status = async re => assert.match(await page.locator("#practice-status").innerText(), re);
    async function screen(step) {
        assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, "横向溢出 " + step);
        if (process.env.QA_DIR) {
            await fs.mkdir(process.env.QA_DIR, {recursive:true});
            await page.screenshot({path:path.join(process.env.QA_DIR, width + "-" + step + ".png"), fullPage:true});
        }
    }
    try {
        const response = await page.goto(url, {waitUntil:"load", timeout:35000});
        assert.ok(response.ok(), "HTTP " + response.status());
        await page.locator(".room-card").first().waitFor();
        assert.equal(await page.locator(".room-card").count(), 5);
        const guestNotice = /合成样例.*模型问答和交接写入需登录本机工作台/;
        assert.match(await page.locator("#page-description").innerText(), guestNotice);
        if (width <= 700) {
            const heights = await page.locator("nav button:visible").evaluateAll(
                buttons => buttons.map(b => b.getBoundingClientRect().height));
            assert.equal(heights.length, 5);
            assert.ok(heights.every(h => h >= 44), "手机导航按钮高度不足 44px");
            console.log(width + "px 导航高度 " + heights.join(", ") + " CSS px");
        }
        await screen("overview");
        await page.locator(".room-card").filter({hasText:"101 房"}).getByRole("button").click();
        assert.match(await page.locator("#dialog-body").innerText(), /查房未通过/);
        await click("用本房演练交接");
        assert.equal(new URL(page.url()).hash, "#handoff");
        assert.match(await page.locator(".practice-heading").innerText(), /101 房/);
        assert.match(await page.locator("#page-description").innerText(), guestNotice);
        await click("确认分派");
        await status(/请先勾选/);
        await page.check("#practice-check");
        await click("确认分派");
        await page.selectOption("#practice-actor", "客房二组");
        await click("确认接手");
        await status(/接手人不符.*客房一组/);
        await screen("mismatch");
        await click("模拟房态更新");
        await status(/v2.*v1.*已失效/);
        assert.equal(await page.getByRole("button", {name:"确认接手"}).count(), 0);
        await click("重新核对");
        assert.equal(await page.isChecked("#practice-check"), false);
        await page.selectOption("#practice-receiver", "客房二组");
        await page.check("#practice-check");
        await click("确认分派");
        await click("确认接手");
        await status(/客房二组已接手 101 房.*人工/);
        await screen("accepted");
        await room(102);
        assert.match(await page.locator(".practice-list").innerText(), /维修单/);
        await room(103);
        assert.match(await page.locator(".practice-list").innerText(), /授权人员决定/);
        await room(104);
        assert.equal(await page.locator(".practice-list li").count(), 2);
        await room(105);
        assert.match(await page.locator(".practice-grid").innerText(), /已过期/);
        await page.fill("#practice-feedback", "自动化回归，非同学互测");
        const [download] = await Promise.all([page.waitForEvent("download"), click("下载演练记录")]);
        const record = JSON.parse(await fs.readFile(await download.path(), "utf8"));
        assert.equal(record.feedback, "自动化回归，非同学互测");
        assert.deepEqual(record.events.slice(0,8).map(r => r.action),
            ["查看核对单","分派被拦截","前台分派","客房二组尝试接手","快照更新","重新核对","前台分派","确认接手"]);
        assert.equal(record.events[7].version, 2);
        assert.equal(record.events[7].state, "已接手");
        assert.equal(record.events.length, 12);
        await page.reload();
        assert.equal(await page.inputValue("#practice-feedback"), "");
        assert.match(await page.locator("#page-description").innerText(), guestNotice);
        assert.equal(await page.locator(".practice-log li").count(), 1);
        await click("房态总览");
        assert.equal(await page.locator("nav").evaluate(n => n.scrollWidth <= n.clientWidth), true);
        await click("规则原文");
        assert.ok(await page.locator("details.evidence").count() > 0);
        await click("知识图谱");
        await page.locator("svg.graph").waitFor();
        await click("房态总览");
        await click("开始交接演练");
        await page.locator(".practice-grid").waitFor();
        assert.deepEqual(errors, []);
        console.log(width + "x" + height + " PASS · 五间样例房、两次拦截、重核与接手、导出 12 条事件、刷新清空、无接口写入");
    } finally {
        await page.close();
    }
}

async function main() {
    let server, browser;
    try {
        if (!process.argv.includes("--live")) server = await serve();
        const origin = server ? "http://127.0.0.1:" + server.address().port : "https://gq001-x.github.io";
        const url = origin + prefix + "index.html";
        console.log(url);
        browser = await chromium.launch({channel:process.env.BROWSER_CHANNEL || "chrome", headless:true});
        for (const [w,h] of [[1440,900],[390,844]]) await check(browser,url,w,h);
    } finally {
        if (browser) await browser.close();
        if (server) server.close();
    }
}
main().catch(e => { console.error(e); process.exitCode=1; });
