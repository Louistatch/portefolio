// node rendre.mjs paysage|portrait [--apercu 5,20,60]
import { createRequire } from "module"; import fs from "fs"; import path from "path"; import { execFileSync } from "child_process";
const { chromium } = createRequire(import.meta.url)("playwright");
const D = import.meta.dirname, R = path.join(D, "rendu"), IPS = 30; fs.mkdirSync(R, { recursive: true });
const [f = "paysage", opt, inst] = process.argv.slice(2), [W, H] = f === "portrait" ? [1080, 1920] : [1920, 1080];
const lire = p => fs.readFileSync(path.join(D, p), "utf8"), js = p => JSON.stringify(JSON.parse(lire(p))).replace(/</g, "\\u003c");
const polices = lire("../rencontre/index.html").split("\n").filter(l => l.startsWith("@font-face")).join("\n");
const html = lire("index.html").replace("/*POLICES*/", () => polices).replace("/*GSAP*/", () => lire("../rencontre/gsap.min.js"))
  .replace("/*PLAN*/", () => js("plan.json")).replace("/*NOMS*/", () => js("certifies.json")).replace("/*W*/", W).replace("/*H*/", H);
async function page() { const b = await chromium.launch(), p = await b.newPage({ viewport: { width: W, height: H } });
  p.on("pageerror", e => { console.error(e); process.exit(1); }); await p.setContent(html); await p.evaluate(() => preparer()); return p; }
if (opt === "--apercu") { const p = await page();
  for (const t of inst.split(",")) { await p.evaluate(t => aller(t), +t); await p.screenshot({ path: path.join(R, `${f}-${t}.png`) }); } await p.context().browser().close(); process.exit(0); }
const IM = path.join(R, "images-" + f), n = Math.round(JSON.parse(lire("plan.json")).fin * IPS);
fs.rmSync(IM, { recursive: true, force: true }); fs.mkdirSync(IM); let s = 0;
await Promise.all([0, 1, 2, 3].map(async () => { const p = await page();
  while (s < n) { const d = s; s += 15; for (let i = d; i < Math.min(n, d + 15); i++) { await p.evaluate(t => aller(t), i / IPS); await p.screenshot({ type: "jpeg", quality: 94, path: path.join(IM, String(i).padStart(5, "0") + ".jpg") }); } }
  await p.context().browser().close(); }));
// Un grain très léger évite les paliers dans les dégradés du ciel. Pas en vertical : il doublerait
// le poids, et ce fichier-là doit passer sous 16 Mo pour WhatsApp.
execFileSync("ffmpeg", ["-y", "-v", "error", "-framerate", String(IPS), "-i", path.join(IM, "%05d.jpg"), "-i", path.join(R, "mixage.wav"),
  "-vf", (f === "portrait" ? "" : "noise=alls=3:allf=t,") + "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
  "-c:v", "libx264", "-preset", "medium", "-crf", f === "portrait" ? "22" : "20", "-maxrate", f === "portrait" ? "1400k" : "6M", "-bufsize", f === "portrait" ? "4M" : "12M", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", path.join(R, `voeux-2027-${f}.mp4`)], { stdio: "inherit" });
fs.rmSync(IM, { recursive: true }); console.log("ok", f);
