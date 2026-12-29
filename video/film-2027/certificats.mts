// Tire les vrais certificats avec le générateur de la plateforme : le code est lu dans api/index.ts,
// pas recopié, pour que le film montre exactement le document que reçoivent les certifiés.
// Seule différence : la note personnelle n'est pas transmise, elle n'a pas à paraître dans un film public.
import fs from "fs"; import path from "path";
const racine = path.resolve(import.meta.dirname, "../..");
const src = fs.readFileSync(path.join(racine, "api/index.ts"), "utf8").split("\n");
const ligne = (d: string) => { const i = src.findIndex(l => l.startsWith(d)); if (i < 0) throw new Error("introuvable : " + d); return i; };
const code = [
  `import path from "path"; import fs from "fs"; import { type Program } from "../../shared/programs.js"; import { qrSvg, urlVerification } from "../../api/qr.js";`,
  `const SITE_URL = "https://louisfarm.com";`, src[ligne("const SIGNATURE_B64")],
  ...src.slice(ligne("function certificateContent("), ligne("async function certificatePdf(")),
  ...src.slice(ligne("async function certificatePdf("), ligne(" * Nom porté par un document officiel") - 1),
  `export { certificatePdf };`].join("\n");
const tmp = path.join(import.meta.dirname, ".certificat.gen.ts"); fs.writeFileSync(tmp, code);
process.chdir(racine);
try {
  const { certificatePdf } = await import(tmp);
  const liste = JSON.parse(fs.readFileSync(path.join(import.meta.dirname, "certifies.json"), "utf8"));
  for (const [i, c] of liste.entries()) fs.writeFileSync(path.join(import.meta.dirname, `tex/cert${String(i + 1).padStart(2, "0")}.pdf`), await certificatePdf({ name: c.name, type: "final", certNo: c.no, issuedAt: c.at }));
} finally { fs.unlinkSync(tmp); }
