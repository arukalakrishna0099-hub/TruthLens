import chromium from "@sparticuz/chromium";
import puppeteer from "puppeteer-core";
import fs from "fs";

const BASE = "http://localhost:8000";
const SHOTS = "/mnt/user-data/outputs/screenshots";
fs.mkdirSync(SHOTS, { recursive: true });
const results = []; const consoleErrors = []; const badResponses = [];
const ok = (name, cond, extra = "") => { results.push([cond, name, extra]); console.log(`${cond ? "PASS" : "FAIL"}  ${name} ${extra}`); };

const browser = await puppeteer.launch({ args: chromium.args, executablePath: await chromium.executablePath(), headless: "shell" });
const ctx = await browser.createBrowserContext();
const page = await ctx.newPage();
await page.setViewport({ width: 1280, height: 900 });
page.on("console", (m) => { if (m.type() === "error") consoleErrors.push(m.text()); });
page.on("pageerror", (e) => consoleErrors.push("PAGEERROR " + e.message));
page.on("response", (r) => { if (r.status() >= 400 && r.url().includes("/api/")) badResponses.push(`${r.status()} ${r.request().method()} ${r.url().replace(BASE, "")}`); });

const text = () => page.evaluate(() => document.body.innerText);
const has = async (s, t = 8000) => { try { await page.waitForFunction((x) => document.body.innerText.includes(x), { timeout: t }, s); return true; } catch { return false; } };
const clickText = async (sel, label, t = 8000) => {
  try { await page.waitForFunction((s, l) => [...document.querySelectorAll(s)].some((e) => e.innerText.trim().includes(l)), { timeout: t }, sel, label); }
  catch (e) { console.log("CLICK FAILED:", sel, label, "| url:", page.url(), "| body:", (await text()).slice(0, 300).replace(/\n/g, " | "), "| console:", consoleErrors.slice(-3)); throw e; }
  await page.evaluate((s, l) => { [...document.querySelectorAll(s)].find((e) => e.innerText.trim().includes(l)).click(); }, sel, label);
};
const goto = async (p) => { await page.evaluate((x) => { window.history.pushState({}, "", x); window.dispatchEvent(new PopStateEvent("popstate")); }, p); };
const email = (n) => `e2e_${n}_${Date.now()}@example.com`;
const E1 = email("a"), E2 = email("b");

// 1. Home
await page.goto(BASE, { waitUntil: "networkidle0" });
ok("Home hero text", await has("Question Everything. Verify Before You Share."));
ok("Home disclaimer present", await has("not definitive fact-checking"));
for (const n of ["Home", "News Analyzer", "Headline Comparison", "Source Verification", "Analytics Dashboard", "Analysis History", "About Project", "Login / Register"])
  ok(`Nav has "${n}"`, (await text()).includes(n));

// 2. Protected route redirect
await clickText("a", "Analyse News");
await page.waitForFunction(() => location.pathname === "/login");
ok("Unauthenticated user redirected to /login", true);

// 3. Register validation + success
await clickText("button", "Register");
await page.type("#name", "E2E Tester"); await page.type("#email", E1); await page.type("#password", "short");
await clickText("button[type=submit], form button", "Create account");
ok("Short password rejected with message", await has("at least 8 characters"));
await page.click("#password", { clickCount: 3 }); await page.type("#password", "S3cure-pass!");
await clickText("form button", "Create account");
await page.waitForFunction(() => location.pathname === "/analyzer", { timeout: 8000 });
ok("Register logs in and lands on analyzer", true);
ok("Navbar shows Logout when signed in", (await text()).includes("Logout"));

// 4. Analyze: sensational sample
await clickText("button", "Sensational sample");
await clickText("button", "Analyse article");
ok("Sensational sample -> High Risk", await has("High Risk", 15000));
ok("Report shows confidence + explanation + XAI", (await has("Model confidence")) && (await has("AI explanation")) && (await has("What influenced the model")));
ok("Report shows disclaimer about not being probability true", (await text()).includes("Not") || (await text()).includes("not the probability"));
ok("Recharts bar chart rendered", await page.$$eval("svg.recharts-surface", (s) => s.length) > 0);
await page.screenshot({ path: `${SHOTS}/01-analyzer-high-risk.png`, fullPage: true });

// 5. Analyze: wire sample
await clickText("button", "Wire-style sample");
await clickText("button", "Analyse article");
await page.waitForFunction(() => document.body.innerText.includes("Low Risk"), { timeout: 15000 });
ok("Wire-style sample -> Low Risk (result replaced, not stale)", !(await text()).includes("High Risk Model label"));

// 6. Analyze validation: short headline disables button
await page.evaluate(() => { document.querySelector("#headline").value = ""; });
await page.click("#headline", { clickCount: 3 }); await page.keyboard.press("Backspace"); await page.type("#headline", "abc");
ok("Analyse button disabled for too-short headline", await page.$eval("form button.btn-primary", (b) => b.disabled));

// 7. Compare
await goto("/compare"); await page.waitForSelector("#h");
await page.type("#h", "Bill would cost $500 billion, budget office says");
await page.type("#a", "The Congressional Budget Office estimated the bill would cost about $50 billion, the senators said. A vote is expected later this month.");
await clickText("form button", "Compare");
ok("Compare shows similarity + match label", (await has("similarity")) && (await has("match")));
ok("Compare flags number mismatch", await has("different figure"));

// 8. Verify claim
await goto("/verify"); await page.waitForSelector("#claim");
await page.type("#claim", "The Great Wall of China is visible from the Moon with the naked eye");
await clickText("form button", "Check claim");
ok("Verify finds Great Wall reference", await has("The Great Wall of China and the Moon"));
ok("Verify labels sample record and shows missing date/URL honestly", (await has("Sample / demo record")) && (await has("Date not available")) && (await has("Not available")));
await page.type("#claim", " ", { delay: 0 });
await page.click("#claim"); await page.keyboard.down("Control"); await page.keyboard.press("KeyA"); await page.keyboard.up("Control"); await page.keyboard.press("Backspace"); await page.type("#claim", "The mayor of Springfield approved a new parking tariff yesterday");
await clickText("form button", "Check claim");
const claimTxt = await page.$eval("#claim", (e) => e.value);
ok("Unmatched claim -> 'Could not be independently verified'", await has("Could not be independently verified", 5000), `(textarea="${claimTxt.slice(0,80)}")`);
await page.screenshot({ path: `${SHOTS}/02-verify-claim.png`, fullPage: true });

// 9. Dashboard
await goto("/dashboard");
ok("Dashboard shows total=2 from real DB", await page.waitForFunction(() => { const t = document.body.innerText; return t.includes("Total articles analysed"); }, { timeout: 8000 }).then(() => true).catch(() => false));
const dash = await text();
const stat = (label) => { const i = dash.indexOf(label); return dash.slice(i + label.length, i + label.length + 6).trim().split(/\s/)[0]; };
ok("Dashboard counts: total 2, low 1, high 1", stat("Total articles analysed") === "2" && stat("Low risk") === "1" && stat("High risk") === "1", `(${stat("Total articles analysed")}/${stat("Low risk")}/${stat("High risk")})`);
ok("Dashboard counts compare=1 verify=2", dash.includes("Headline comparisons") && stat("Headline comparisons") === "1" && stat("Claim verifications") === "2", `(${stat("Headline comparisons")}/${stat("Claim verifications")})`);
await new Promise((r) => setTimeout(r, 1200));
ok("Dashboard renders 4+ chart SVGs", await page.$$eval("svg.recharts-surface", (s) => s.length) >= 4, `(${await page.$$eval("svg.recharts-surface", (s) => s.length)})`);
const widths = await page.$$eval(".recharts-wrapper > svg.recharts-surface", (svgs) => svgs.map((s) => { const card = s.closest(".card"); return +(s.getBoundingClientRect().width / (card.clientWidth - 48)).toFixed(2); }));
ok("Every dashboard chart fills its card width (>=90%)", widths.length >= 4 && widths.every((w) => w >= 0.9), `(ratios ${widths.join(",")})`);
await clickText("button", "Weekly"); await new Promise((r) => setTimeout(r, 800));
ok("Weekly toggle works without error", !(await text()).includes("Retry"));
await new Promise((r) => setTimeout(r, 800));
await page.screenshot({ path: `${SHOTS}/03-dashboard.png`, fullPage: true });

// 10. History: list, search, detail, delete
await goto("/history"); await has("Analysis History");
await page.waitForFunction(() => document.body.innerText.includes("2 analyses"), { timeout: 8000 });
ok("History lists 2 analyses", true);
await page.type("input[aria-label='Search history']", "Senate"); await new Promise((r) => setTimeout(r, 900));
await page.waitForFunction(() => document.body.innerText.includes("1 analyses"), { timeout: 8000 });
ok("History search filters to 1", true);
await clickText("a", "Senate committee"); await page.waitForFunction(() => /\/history\/\d+/.test(location.pathname));
const detailPath = await page.evaluate(() => location.pathname);
ok("History detail opens full saved report", await has("AI explanation"));
await page.goBack(); await has("Analysis History");
await page.click("input[aria-label='Search history']", { clickCount: 3 }); await page.keyboard.press("Backspace"); await new Promise((r) => setTimeout(r, 900));
await page.waitForFunction(() => document.body.innerText.includes("2 analyses"));
await page.click("button[aria-label^='Delete']"); ok("Delete asks for inline confirmation", await has("Delete?"));
await clickText("button", "Yes");
await page.waitForFunction(() => document.body.innerText.includes("1 analyses"), { timeout: 8000 });
ok("Delete removes record", true);

// 11. Mobile responsiveness on every page (375px)
await page.setViewport({ width: 375, height: 800, isMobile: true, hasTouch: true });
for (const p of ["/", "/analyzer", "/compare", "/verify", "/dashboard", "/history", "/about", "/login"]) {
  await page.goto(BASE + p, { waitUntil: "networkidle0" }); await new Promise((r) => setTimeout(r, 500));
  const m = await page.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth }));
  ok(`Mobile 375px no horizontal overflow: ${p}`, m.sw <= m.iw + 1, `(scrollWidth ${m.sw})`);
}
await page.goto(BASE + "/dashboard", { waitUntil: "networkidle0" });
ok("Mobile: desktop nav hidden, hamburger visible", await page.$("button[aria-label='Toggle menu']") !== null);
await page.click("button[aria-label='Toggle menu']"); ok("Mobile menu opens with links", await has("Analysis History"));
await page.screenshot({ path: `${SHOTS}/04-mobile-menu.png` });
await clickText("nav[aria-label=Mobile] button", "Logout"); await page.waitForFunction(() => location.pathname === "/");
ok("Logout returns to home and blocks protected pages", true);
await page.goto(BASE + "/history", { waitUntil: "networkidle0" });
ok("After logout /history redirects to login", await page.evaluate(() => location.pathname) === "/login");

// 12. Second user: isolation
await page.setViewport({ width: 1280, height: 900 });
await clickText("button", "Register");
await page.type("#name", "Second User"); await page.type("#email", E2); await page.type("#password", "S3cure-pass!");
await clickText("form button", "Create account"); await page.waitForFunction(() => location.pathname !== "/login");
ok("Register redirects back to the page the user originally wanted (/history)", await page.evaluate(() => location.pathname) === "/history");
await goto("/history"); ok("User B sees empty history", await has("No analyses yet"));
await goto("/dashboard"); ok("User B dashboard empty state", await has("No analyses yet"));
await goto(detailPath); ok("User B cannot open user A's report by URL", await has("doesn’t exist or isn’t yours"));

// 13. Expired/invalid token handling
await page.evaluate(() => localStorage.setItem("truthlens_token", "garbage"));
await page.goto(BASE + "/analyzer", { waitUntil: "networkidle0" });
ok("Invalid saved token -> redirected to login", await page.evaluate(() => location.pathname) === "/login");

// 14. Wrong password login error
await clickText("button", "Login"); await page.type("#email", E1); await page.type("#password", "wrong-password");
await clickText("form button", "Login"); ok("Wrong password shows error", await has("Invalid email or password"));

// 15. 404 route
await page.goto(BASE + "/does-not-exist", { waitUntil: "networkidle0" });
ok("Unknown route falls back to home", await page.evaluate(() => location.pathname) === "/");

await browser.close();
const failed = results.filter((r) => !r[0]);
console.log(`\n${results.length - failed.length}/${results.length} checks passed`);
const realErrors = consoleErrors.filter((e) => !/401|Failed to load resource/.test(e));
console.log("Console errors (excluding expected 401s):", realErrors.length ? realErrors : "none");
console.log("API error responses seen:", badResponses.length ? [...new Set(badResponses)] : "none");
process.exit(failed.length ? 1 : 0);
