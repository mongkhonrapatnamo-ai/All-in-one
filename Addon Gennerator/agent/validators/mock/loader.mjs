// ให้ Node โหลดสคริปต์แบบที่ Bedrock โหลด:
//   - "@minecraft/server" / "@minecraft/server-ui" → ตัวจำลองในโฟลเดอร์นี้
//   - import "./skills" (ไม่มี .js) → เติม .js ให้เอง (Bedrock ยอม แต่ Node ไม่ยอม)
import { registerHooks } from "node:module";
import { existsSync } from "node:fs";
import { fileURLToPath, pathToFileURL } from "node:url";
import path from "node:path";

const here = path.dirname(fileURLToPath(import.meta.url));
const MAP = {
    "@minecraft/server": pathToFileURL(path.join(here, "server.mjs")).href,
    "@minecraft/server-ui": pathToFileURL(path.join(here, "server-ui.mjs")).href,
};

registerHooks({
    resolve(specifier, context, next) {
        if (MAP[specifier]) return { url: MAP[specifier], shortCircuit: true, format: "module" };
        if (specifier.startsWith("@minecraft/")) {
            throw new Error(`โมดูล ${specifier} ไม่มีในตัวจำลอง (เกมจริงต้องประกาศใน manifest ด้วย)`);
        }
        if ((specifier.startsWith("./") || specifier.startsWith("../")) && context.parentURL) {
            const base = fileURLToPath(new URL(specifier, context.parentURL));
            if (!path.extname(base) && existsSync(base + ".js")) {
                return { url: pathToFileURL(base + ".js").href, shortCircuit: true, format: "module" };
            }
        }
        return next(specifier, context);
    },
    load(url, context, next) {
        if (url.endsWith(".js") && url.startsWith("file:")) {
            const r = next(url, { ...context, format: "module" });
            return { ...r, format: "module" };
        }
        return next(url, context);
    },
});
