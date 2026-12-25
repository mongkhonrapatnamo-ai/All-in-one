import { FormCancelationReason } from '../enums.js';

/** Builds the @minecraft/server-ui namespace bound to one simulator context. */
export function buildServerUi(ctx) {
  class FormBase {
    constructor(kind) { this._form = { kind, controls: [], buttons: [] }; }
    title(t) { this._form.title = text(t, ctx); return this; }
    show(player) {
      if (!player || typeof player.name !== 'string') {
        return Promise.reject(new TypeError('form.show() ต้องส่ง Player'));
      }
      if (!player.isValid) {
        return Promise.reject(new Error(`ผู้เล่น ${player.name} ไม่ valid แล้ว`));
      }
      return ctx.forms.show(player, this._form);
    }
  }

  class ActionFormData extends FormBase {
    constructor() { super('ActionFormData'); }
    body(b) { this._form.body = text(b, ctx); return this; }
    button(label, iconPath) {
      this._form.buttons.push({ text: text(label, ctx), iconPath });
      return this;
    }
    divider() { this._form.buttons.push({ divider: true }); return this; }
    header(t) { this._form.buttons.push({ header: text(t, ctx) }); return this; }
    label(t) { this._form.buttons.push({ label: text(t, ctx) }); return this; }
  }

  class MessageFormData extends FormBase {
    constructor() { super('MessageFormData'); }
    body(b) { this._form.body = text(b, ctx); return this; }
    button1(label) { this._form.button1 = text(label, ctx); return this; }
    button2(label) { this._form.button2 = text(label, ctx); return this; }
  }

  class ModalFormData extends FormBase {
    constructor() { super('ModalFormData'); }
    toggle(label, defaultValue) {
      const def = typeof defaultValue === 'object' ? defaultValue?.defaultValue : defaultValue;
      this._form.controls.push({ type: 'toggle', label: text(label, ctx), defaultValue: !!def });
      return this;
    }
    slider(label, min, max, step, defaultValue) {
      const opts = typeof step === 'object' ? step : { valueStep: step, defaultValue };
      this._form.controls.push({
        type: 'slider', label: text(label, ctx), min, max,
        step: opts?.valueStep ?? 1, defaultValue: opts?.defaultValue ?? min,
      });
      return this;
    }
    dropdown(label, options, defaultValueIndex) {
      const idx = typeof defaultValueIndex === 'object' ? defaultValueIndex?.defaultValueIndex : defaultValueIndex;
      this._form.controls.push({
        type: 'dropdown', label: text(label, ctx),
        options: (options ?? []).map((o) => text(o, ctx)), defaultValueIndex: idx ?? 0,
      });
      return this;
    }
    textField(label, placeholderText, defaultValue) {
      const def = typeof defaultValue === 'object' ? defaultValue?.defaultValue : defaultValue;
      this._form.controls.push({
        type: 'textField', label: text(label, ctx),
        placeholderText: text(placeholderText, ctx), defaultValue: def ?? '',
      });
      return this;
    }
    submitButton(label) { this._form.submitButton = text(label, ctx); return this; }
    divider() { this._form.controls.push({ type: 'divider' }); return this; }
    header(t) { this._form.controls.push({ type: 'header', label: text(t, ctx) }); return this; }
    label(t) { this._form.controls.push({ type: 'label', label: text(t, ctx) }); return this; }
  }

  return {
    ActionFormData,
    MessageFormData,
    ModalFormData,
    FormCancelationReason,
    FormRejectError: class FormRejectError extends Error {},
    uiManager: {
      closeAllForms(player) {
        ctx.forms.cancelAll();
      },
    },
  };
}

function text(v, ctx) {
  if (v == null) return '';
  if (typeof v === 'string') return v;
  // RawMessage support
  if (v.rawtext) return v.rawtext.map((x) => text(x, ctx)).join('');
  if (v.text !== undefined) return String(v.text);
  if (v.translate !== undefined) return String(v.translate);
  return String(v);
}
