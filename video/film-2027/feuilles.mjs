// Supports de cours et carton de vœux, imprimés en images pour la table.
import { createRequire } from "module"; const { chromium } = createRequire(import.meta.url)("playwright"); import fs from "fs";
const A="../../client/public/academy/", b=await chromium.launch(), p=await b.newPage({viewport:{width:1188,height:840},deviceScaleFactor:2});
for (const [n,f] of Object.entries({qbuf:"qgis/qgis-buffer",qsym:"qgis/qgis-symbology",qint:"qgis/qgis-interface",pipe:"meal/meal-report-pipeline",camp:"tof/tof-calendrier-campagne",flux:"tof/tof-flux-argent",qtab:"qgis/qgis-attribute-table"})) {
 await p.setContent(`<style>body{margin:0;background:#fff;display:grid;place-items:center;height:840px}svg{width:1080px;height:auto;max-height:780px}</style>`+fs.readFileSync(A+f+".svg","utf8")); await p.screenshot({path:`tex/${n}.png`}); }
const R="../", f=fs.readFileSync(R+"rencontre/index.html","utf8").match(/@font-face\{[^}]*\}/g).join("");
await p.close(); const q=await b.newPage({viewport:{width:1188,height:840},deviceScaleFactor:3});
await q.setContent(`<style>${f}body{margin:0;background:#fbf9f4;height:840px;display:grid;place-items:center;font-family:Lora;color:#04211a;text-align:center}h1{font-weight:600;font-size:104px;line-height:1.08;margin:0;letter-spacing:-1px}i{display:block;width:90px;height:3px;background:#c98a2b;margin:44px auto 0}</style><div><h1>BONNE<br>ET HEUREUSE<br>ANNÉE 2027 !</h1><i></i></div>`); await q.evaluate(()=>document.fonts.ready); await q.screenshot({path:R+"film-2027/tex/voeux.png"});
await q.setContent(`<style>${f}body{margin:0;background:#fbf9f4;height:840px;display:grid;place-items:center;font-family:Lora;color:#04211a}h1{font-weight:600;font-size:330px;margin:0;letter-spacing:-8px}</style><h1>2027</h1>`); await q.evaluate(()=>document.fonts.ready); await q.screenshot({path:R+"film-2027/tex/a2027.png"});
await b.close();
