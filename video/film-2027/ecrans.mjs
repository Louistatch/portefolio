// Filme la vraie plateforme (code du dépôt, servi par Vite) avec le vrai catalogue.
// L'API n'est pas joignable d'ici : ses réponses publiques sont reconstituées à partir des lignes lues en base.
import { createRequire } from "module"; import { spawn } from "child_process"; import fs from "fs";
const { chromium } = createRequire(import.meta.url)("playwright");
const src = fs.readFileSync("../../api/index.ts", "utf8"), bout = (a, b) => src.slice(src.indexOf(a), src.indexOf(b, src.indexOf(a)));
const base = JSON.parse(fs.readFileSync("tex/base.json", "utf8"));
const OUTILS = eval("(" + bout("const OUTILS", "\n};").replace(/^[^=]*= /, "") + "\n})");
const cours = base.cours, nb = Object.fromEntries(base.lecons.map(l => [l.course_id, l]));
const modules = cours.filter(c => OUTILS[c.code]).map(c => ({ code: c.code, ...OUTILS[c.code], titreProjet: c.title, description: c.description, niveau: c.level, lecons: nb[c.id].n, exercices: nb[c.id].ex }));
const m = (d) => d.toLocaleDateString("fr-FR", { month: "long", year: "numeric" });
const sessions = [2026, 2027].flatMap(a => [0, 2, 4, 6, 8, 10].map(k => { const d = new Date(a, k, 1), f = new Date(a, k + 1, 0), s = new Date(a, k + 1, 1), n = new Date(); return { id: `${a}-${k + 1}`, moisInscription: m(d), moisDemarrage: m(s), debutInscription: d.toISOString(), finInscription: f.toISOString(), demarrage: s.toISOString(), statut: n > f ? "terminee" : n >= d ? "ouverte" : "a_venir" }; }));
const landing = { modules, admissionContinue: true, seuilAdmission: 21, questionsTest: 30, moisAcces: 3, chiffres: { etudiants: base.etudiants, admis: base.admis, cours: modules.length, lecons: modules.reduce((n, x) => n + x.lecons, 0), exercices: modules.reduce((n, x) => n + x.exercices, 0) }, calendrier: { sessions: sessions.filter(s => s.statut !== "terminee").slice(0, 6), courante: sessions.find(s => s.statut === "ouverte") ?? null, prochaine: sessions.find(s => s.statut === "a_venir") } };
const polices = fs.readFileSync("../rencontre/index.html", "utf8").match(/@font-face\{[^}]*\}/g).join("").replaceAll("'Jakarta'", "'Plus Jakarta Sans'");
const vite = spawn("npx", ["vite", "--port", "5199", "--config", "vite.config.ts"], { cwd: "../..", detached: true, stdio: "ignore" });
const nav = await chromium.launch();
try {
  const page = await nav.newPage({ viewport: { width: 400, height: 860 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true });
  page.on("pageerror", e => console.log("ERR", e.message));
  await page.route(u => u.pathname.startsWith("/api/"), r => { const p = new URL(r.request().url()).pathname; return r.fulfill({ json: p.endsWith("/landing") ? landing : p.endsWith("/courses") ? cours : [] }); });
  await page.route(u => u.hostname !== "localhost", r => r.abort());
  await page.addInitScript(() => { for (const k of ["cookie-consent", "cookie_consent", "cookieConsent"]) localStorage.setItem(k, "declined"); });
  for (let i = 0; i < 40; i++) { try { await page.goto("http://localhost:5199/elearning", { timeout: 40000 }); break; } catch { await new Promise(r => setTimeout(r, 500)); } }
  await page.addStyleTag({ content: polices }); await page.waitForTimeout(4000);
  const H = await page.evaluate(() => document.documentElement.scrollHeight); console.log("hauteur", H, await page.evaluate(() => [...document.querySelectorAll("button")].map(b => b.textContent.trim()).slice(0, 12)));
  for (let y = 0; y < H; y += 700) { await page.evaluate(y => scrollTo(0, y), y); await page.waitForTimeout(80); }
  await page.evaluate(() => scrollTo(0, 0)); await page.waitForTimeout(500);
  await page.screenshot({ path: "tex/plateforme.png", fullPage: true });
} finally { await nav.close(); process.kill(-vite.pid); }
