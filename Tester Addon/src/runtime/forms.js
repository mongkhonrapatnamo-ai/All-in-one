/**
 * Tracks @minecraft/server-ui forms that scripts have opened.
 *
 * In a real game the player taps a button; here the answer comes from the web
 * dashboard, from a scenario step, or from the auto-responder (which always picks
 * the first option) so headless runs never hang.
 */
import { FormCancelationReason } from './enums.js';

let nextFormId = 1;

export class FormManager {
  constructor(ctx) {
    this.ctx = ctx;
    this.pending = new Map();
    this.queued = new Map(); // playerName -> [response, ...] queued by scenarios
    this.autoRespond = false;
    this.history = [];
  }

  queueResponse(playerName, response) {
    if (!this.queued.has(playerName)) this.queued.set(playerName, []);
    this.queued.get(playerName).push(response);
  }

  show(player, form) {
    const id = nextFormId++;
    const record = { id, player: player.name, form, opened: this.ctx.system.currentTick };
    this.history.push(record);
    this.ctx.logger.info('form', `${player.name} เปิดฟอร์ม ${form.kind} "${form.title ?? ''}" (#${id})`);
    this.ctx.ui.push({ kind: 'form', form: serializeForm(id, player, form) });

    return new Promise((resolve) => {
      const entry = { id, player, form, resolve };
      this.pending.set(id, entry);

      const queued = this.queued.get(player.name);
      if (queued && queued.length) {
        const answer = queued.shift();
        setImmediate(() => this.respond(id, answer));
        return;
      }
      if (this.autoRespond) {
        setImmediate(() => this.respond(id, defaultAnswer(form)));
      }
    });
  }

  respond(id, answer) {
    const entry = this.pending.get(id);
    if (!entry) {
      this.ctx.logger.warn('form', `ไม่มีฟอร์ม #${id} ที่รอคำตอบอยู่`);
      return false;
    }
    this.pending.delete(id);
    const response = buildResponse(entry.form, answer);
    this.ctx.logger.info('form', `${entry.player.name} ตอบฟอร์ม #${id}: ${describeAnswer(response)}`);
    this.ctx.ui.push({ kind: 'formClosed', id });
    entry.resolve(response);
    return true;
  }

  cancelAll(reason = FormCancelationReason.UserClosed) {
    for (const id of [...this.pending.keys()]) this.respond(id, { canceled: true, reason });
  }

  list() {
    return [...this.pending.values()].map((e) => serializeForm(e.id, e.player, e.form));
  }
}

function serializeForm(id, player, form) {
  return {
    id,
    player: player.name,
    kind: form.kind,
    title: form.title,
    body: form.body,
    buttons: form.buttons,
    controls: form.controls,
    button1: form.button1,
    button2: form.button2,
  };
}

function defaultAnswer(form) {
  if (form.kind === 'ActionFormData') return { selection: 0 };
  if (form.kind === 'MessageFormData') return { selection: 0 };
  return { formValues: (form.controls ?? []).map(defaultControlValue) };
}

function defaultControlValue(c) {
  switch (c.type) {
    case 'toggle': return c.defaultValue ?? false;
    case 'slider': return c.defaultValue ?? c.min ?? 0;
    case 'dropdown': return c.defaultValueIndex ?? 0;
    case 'textField': return c.defaultValue ?? '';
    default: return undefined;
  }
}

function buildResponse(form, answer) {
  if (answer?.canceled) {
    return {
      canceled: true,
      cancelationReason: answer.reason ?? FormCancelationReason.UserClosed,
      selection: undefined,
      formValues: undefined,
    };
  }
  if (form.kind === 'ModalFormData') {
    return { canceled: false, cancelationReason: undefined, formValues: answer.formValues ?? [] };
  }
  return { canceled: false, cancelationReason: undefined, selection: answer.selection ?? 0 };
}

function describeAnswer(r) {
  if (r.canceled) return `ยกเลิก (${r.cancelationReason})`;
  if (r.formValues) return `formValues=${JSON.stringify(r.formValues)}`;
  return `selection=${r.selection}`;
}
