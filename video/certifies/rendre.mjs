// node rendre.mjs [certifies.json] [--apercu 1.5,6,22]
import { createRequire } from "module"; import fs from "fs"; import path from "path"; import { execFileSync } from "child_process";
const { chromium } = createRequire(import.meta.url)("playwright");
const D = import.meta.dirname, R = path.join(D, "rendu"), IPS = 30; fs.mkdirSync(R, { recursive: true });
const a = process.argv.slice(2), ap = a.indexOf("--apercu"), src = a[0] && !a[0].startsWith("--") ? a[0] : path.join(D, "certifies.json");
const voisin = path.join(D, "../rencontre"); // polices et GSAP : partagés avec la vidéo de rencontre
const polices = fs.readFileSync(path.join(voisin, "index.html"), "utf8").split("\n").filter(l => l.startsWith("@font-face")).join("\n");
const html = fs.readFileSync(path.join(D, "index.html"), "utf8").replace("/*POLICES*/", () => polices)
  .replace("/*GSAP*/", () => fs.readFileSync(path.join(voisin, "gsap.min.js"), "utf8")).replace("/*DONNEES*/", () => JSON.stringify(JSON.parse(fs.readFileSync(src, "utf8"))).replace(/</g, "\\u003c"));
const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1080, height: 1920 } });
p.on("pageerror", e => { console.error(e); process.exit(1); });
await p.setContent(html); await p.evaluate(() => preparer()); const rep = await p.evaluate(() => REPERES); console.log(rep);
if (ap >= 0) { for (const t of a[ap + 1].split(",")) { await p.evaluate(t => aller(t), +t); await p.screenshot({ path: path.join(R, `apercu-${t}.png`) }); } await b.close(); process.exit(0); }
execFileSync("python3", [path.join(D, "son.py"), JSON.stringify(rep), path.join(R, "son.wav")]);
const out = path.join(R, "certifies.mp4"), IM = path.join(R, "images"), n = Math.round(rep.fin * IPS);
fs.rmSync(IM, { recursive: true, force: true }); fs.mkdirSync(IM);
// Chaque image ne dépend que de son instant : plusieurs navigateurs se partagent la durée.
let suivante = 0; const lot = 15;
await Promise.all([b, ...await Promise.all([1, 2, 3].map(() => chromium.launch()))].map(async (nav, k) => {
  const q = k ? await nav.newPage({ viewport: { width: 1080, height: 1920 } }) : p;
  if (k) { await q.setContent(html); await q.evaluate(() => preparer()); }
  while (suivante < n) { const d = suivante; suivante += lot;
    for (let i = d; i < Math.min(n, d + lot); i++) { await q.evaluate(t => aller(t), i / IPS); await q.screenshot({ type: "jpeg", quality: 95, path: path.join(IM, String(i).padStart(5, "0") + ".jpg") }); } }
  await nav.close();
}));
execFileSync("ffmpeg", ["-y", "-v", "error", "-framerate", String(IPS), "-i", path.join(IM, "%05d.jpg"), "-i", path.join(R, "son.wav"),
  "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
  "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], { stdio: "inherit" });
fs.rmSync(IM, { recursive: true }); console.log(out);
