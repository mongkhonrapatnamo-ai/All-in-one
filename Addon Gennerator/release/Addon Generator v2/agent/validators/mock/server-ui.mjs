// ตัวจำลอง @minecraft/server-ui 2.x — ฟอร์มจะ "กด" ปุ่มตามที่ตัวทดสอบสั่งไว้ใน globalThis.__GEN_UI
import { REPORT } from "@minecraft/server";
export * from "./server_ui_generated.mjs";

// next  = ปุ่มที่จะกดเสมอ · queue = ลำดับปุ่มที่จะกด (ใช้ก่อน next) · budget = กดได้อีกกี่ฟอร์มแล้วปิด
// (เมนูที่ย้อนกลับมาหน้าเดิมหลังเลือก เช่น ตู้เสื้อผ้า จะวนไม่รู้จบถ้าไม่มี budget — คนจริงกดปิดเอง)
const UI = globalThis.__GEN_UI ?? (globalThis.__GEN_UI = { next: 0, queue: [], budget: 6, shown: [] });
UI.queue ??= [];
UI.budget ??= 6;

export const FormCancelationReason = Object.freeze({ UserBusy: "UserBusy", UserClosed: "UserClosed" });
export const FormRejectReason = Object.freeze({ MalformedResponse: "MalformedResponse", PlayerQuit: "PlayerQuit", ServerShutdown: "ServerShutdown" });

function text(v, where) {
    if (typeof v === "string") return v;
    if (v && typeof v === "object" && (v.rawtext || v.translate || v.text)) return JSON.stringify(v);
    throw new TypeError(`${where} ต้องเป็นข้อความ (ได้ ${typeof v})`);
}

class Base {
    constructor() {
        this._title = "";
        this._items = [];
    }
    title(t) { this._title = text(t, "title"); return this; }
    show(player) {
        if (!player || player.typeId !== "minecraft:player") return Promise.reject(new TypeError("form.show ต้องส่งผู้เล่น"));
        UI.shown.push({ type: this.constructor.name, title: this._title, items: this._items.length });
        REPORT.stats.forms = (REPORT.stats.forms ?? 0) + 1;
        if (globalThis.__GEN_ARENA?.showForm) return globalThis.__GEN_ARENA.showForm(this, player);   // สนามทดลอง: ผู้เล่นกดเอง
        if (UI.budget <= 0) return Promise.resolve({ canceled: true, cancelationReason: "UserClosed" });
        UI.budget--;
        return Promise.resolve(this._answer());
    }
}

export class ActionFormData extends Base {
    body(t) { this._body = text(t, "body"); return this; }
    button(t, icon) {
        text(t, "button");
        if (icon !== undefined && typeof icon !== "string") throw new TypeError("button icon ต้องเป็นข้อความ (path ของรูป)");
        this._items.push(t);
        (this._icons ??= [])[this._items.length - 1] = icon;
        return this;
    }
    header(t) { return this; }
    label(t) { return this; }
    divider() { return this; }
    _answer() {
        if (!this._items.length) return { canceled: true, cancelationReason: "UserClosed" };
        const want = UI.queue.length ? UI.queue.shift() : UI.next;
        const sel = Math.min(want, this._items.length - 1);
        return { canceled: false, selection: sel };
    }
}

export class MessageFormData extends Base {
    body(t) { this._body = text(t, "body"); return this; }
    button1(t) { text(t, "button1"); this._items.push(t); return this; }
    button2(t) { text(t, "button2"); this._items.push(t); return this; }
    _answer() { return { canceled: false, selection: 0 }; }
}

export class ModalFormData extends Base {
    textField(label, placeholder, opts) { text(label, "textField"); this._items.push(["text", opts?.defaultValue ?? "", label, { placeholder }]); return this; }
    toggle(label, opts) { text(label, "toggle"); this._items.push(["toggle", opts?.defaultValue ?? false, label]); return this; }
    slider(label, min, max, opts) {
        text(label, "slider");
        if (typeof min !== "number" || typeof max !== "number") throw new TypeError("slider (2.x): slider(label, min, max, {valueStep, defaultValue})");
        this._items.push(["slider", opts?.defaultValue ?? min, label, { min, max, step: opts?.valueStep ?? 1 }]);
        return this;
    }
    dropdown(label, options, opts) {
        text(label, "dropdown");
        if (!Array.isArray(options)) throw new TypeError("dropdown: options ต้องเป็น array");
        this._items.push(["dropdown", opts?.defaultValueIndex ?? 0, label, { options }]);
        return this;
    }
    submitButton(t) { this._submit = t; return this; }
    header(t) { return this; }
    label(t) { return this; }
    divider() { return this; }
    _answer() { return { canceled: false, formValues: this._items.map((i) => i[1]) }; }
}

export const uiManager = { closeAllForms() { } };
