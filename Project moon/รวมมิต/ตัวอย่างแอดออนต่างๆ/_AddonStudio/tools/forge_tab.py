# -*- coding: utf-8 -*-
"""แท็บ "ปั้นแอดออนใหม่"

ซ้าย  = กล่องลากไฟล์ + รายชื่อไฟล์ที่อ่านได้ + รายชื่อชิ้นงาน
ขวา   = ค่าของชิ้นงานที่เลือกอยู่ (เปลี่ยนตามประเภท)
ล่าง  = ปัญหาที่เจอ + ปุ่มสร้าง

ไฟล์ที่ลากเข้ามาไม่ถูกแตะเลย ทุกอย่างก๊อปไปเขียนใหม่ในโฟลเดอร์ผลลัพธ์
"""
import os
import queue
import sys
import threading
import traceback

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forge                                                   # noqa: E402
from manager_tab import (BG, CARD, FG, DIM, LINE, OK, WARN, ERR, ACCENT, SEL,
                         FONT, FONT_B, FONT_H, FONT_S, MONO, Scroller,
                         load_cfg, save_cfg)                    # noqa: E402

DROP_IDLE = 'ลากไฟล์มาวางตรงนี้'
DROP_HINT = ('.geo.json  .bbmodel  .png  .animation.json  .particle.json  .ogg'
             '\nลากทีละไฟล์ หลายไฟล์ หรือทั้งโฟลเดอร์ก็ได้')
NONE_LABEL = '- ไม่ใช้ -'


class ForgeTab(object):
    def __init__(self, parent, win):
        self.frame = parent
        self.win = win
        self.cfg = load_cfg()
        self.paths = []
        self.project = forge.inspect([])
        self.current = None
        self.rows = {}
        self.logq = queue.Queue()
        self.building = False
        self._quiet = False
        self._build_ui()
        self.win.after(80, self._pump)
        self._refresh_all()

    # ============================================================== ui

    def _build_ui(self):
        top = tk.Frame(self.frame, bg=BG)
        top.pack(fill='x', padx=14, pady=(12, 6))
        tk.Label(top, text='ปั้นแอดออนใหม่', bg=BG, fg=FG,
                 font=FONT_H).pack(side='left')
        tk.Label(top, text='  โยนไฟล์เข้ามา แล้วมันจัดเป็นแอดออนที่เล่นได้ให้เอง',
                 bg=BG, fg=DIM, font=FONT_S).pack(side='left', pady=(4, 0))

        self.v_ns = tk.StringVar(value='mb')
        self.v_name = tk.StringVar(value='Addon')
        tk.Entry(top, textvariable=self.v_ns, bg=CARD, fg=FG, font=FONT,
                 relief='flat', insertbackground=FG,
                 width=8).pack(side='right', ipady=3)
        tk.Label(top, text='  namespace ', bg=BG, fg=DIM,
                 font=FONT_S).pack(side='right')
        tk.Entry(top, textvariable=self.v_name, bg=CARD, fg=FG, font=FONT,
                 relief='flat', insertbackground=FG,
                 width=18).pack(side='right', ipady=3)
        tk.Label(top, text='ชื่อชุด ', bg=BG, fg=DIM, font=FONT_S).pack(side='right')
        for v in (self.v_ns, self.v_name):
            v.trace_add('write', lambda *a: self._on_head())

        body = tk.Frame(self.frame, bg=BG)
        body.pack(fill='both', expand=True, padx=14)

        # ---------------------------------------------------- ซ้าย
        left = tk.Frame(body, bg=BG, width=400)
        left.pack(side='left', fill='both')
        left.pack_propagate(False)

        self.drop = tk.Label(left, text=DROP_IDLE + '\n\n' + DROP_HINT,
                             bg=CARD, fg=DIM, font=FONT, justify='center',
                             height=5, highlightbackground=LINE,
                             highlightthickness=1)
        self.drop.pack(fill='x')
        self._enable_dnd()

        btns = tk.Frame(left, bg=BG)
        btns.pack(fill='x', pady=6)
        for text, fn in (('เลือกไฟล์...', self.pick_files),
                         ('โฟลเดอร์...', self.pick_dir),
                         ('ล้างทั้งหมด', self.clear)):
            tk.Button(btns, text=text, command=fn, bg=CARD, fg=FG, font=FONT_S,
                      relief='flat', activebackground=SEL, activeforeground=FG,
                      padx=10, pady=3, cursor='hand2').pack(side='left', padx=(0, 5))

        tk.Label(left, text='ไฟล์ที่อ่านได้', bg=BG, fg=ACCENT, font=FONT_B,
                 anchor='w').pack(fill='x', pady=(4, 2))
        self.files = Scroller(left)
        self.files.pack(fill='both', expand=True)

        head = tk.Frame(left, bg=BG)
        head.pack(fill='x', pady=(8, 2))
        tk.Label(head, text='ชิ้นงานในแอดออนนี้', bg=BG, fg=ACCENT,
                 font=FONT_B).pack(side='left')
        tk.Button(head, text='+ เอนทิตี้', command=lambda: self.add('entity'),
                  bg=CARD, fg=DIM, font=FONT_S, relief='flat', padx=8, pady=1,
                  activebackground=SEL, activeforeground=FG,
                  cursor='hand2').pack(side='right', padx=2)
        tk.Button(head, text='+ ไอเทม', command=lambda: self.add('item'),
                  bg=CARD, fg=DIM, font=FONT_S, relief='flat', padx=8, pady=1,
                  activebackground=SEL, activeforeground=FG,
                  cursor='hand2').pack(side='right', padx=2)
        self.list = Scroller(left, height=170)
        self.list.pack(fill='x')
        self.list.pack_propagate(False)

        # ---------------------------------------------------- ขวา
        right = tk.Frame(body, bg=CARD)
        right.pack(side='right', fill='both', expand=True, padx=(12, 0))
        self.form = Scroller(right)
        self.form.configure(bg=CARD)
        self.form.canvas.configure(bg=CARD)
        self.form.body.configure(bg=CARD)
        self.form.pack(fill='both', expand=True, padx=12, pady=12)

        # ---------------------------------------------------- ล่าง
        self.msg = tk.Text(self.frame, height=5, bg=CARD, fg=DIM, font=MONO,
                           relief='flat', wrap='word', padx=10, pady=8)
        self.msg.pack(fill='x', padx=14, pady=(8, 0))
        for tag, col in (('error', ERR), ('warn', WARN), ('ok', OK), ('info', DIM)):
            self.msg.tag_configure(tag, foreground=col)
        self.msg.configure(state='disabled')

        bot = tk.Frame(self.frame, bg=BG)
        bot.pack(fill='x', padx=14, pady=10)
        self.btn = tk.Button(bot, text='สร้างแอดออน', command=self.do_build,
                             bg=ACCENT, fg='#04212b', font=FONT_B, relief='flat',
                             activebackground='#59e6ff', padx=20, pady=6,
                             cursor='hand2')
        self.btn.pack(side='right')
        tk.Button(bot, text='เปิดโฟลเดอร์ผลลัพธ์', command=self.open_out,
                  bg=CARD, fg=DIM, font=FONT, relief='flat', padx=12, pady=6,
                  activebackground=SEL, activeforeground=FG,
                  cursor='hand2').pack(side='right', padx=8)
        self.status = tk.Label(bot, text='', bg=BG, fg=DIM, font=FONT_S,
                               anchor='w')
        self.status.pack(side='left', fill='x', expand=True)

    # ============================================================== ลากไฟล์

    def _enable_dnd(self):
        try:
            from tkinterdnd2 import DND_FILES
        except Exception:
            self.drop.configure(text='กดปุ่มข้างล่างเพื่อเลือกไฟล์\n\n' + DROP_HINT)
            return
        try:
            self.drop.drop_target_register(DND_FILES)
            self.drop.dnd_bind('<<Drop>>', self._on_drop)
            self.drop.dnd_bind('<<DropEnter>>',
                               lambda e: self.drop.configure(bg=SEL, fg=FG))
            self.drop.dnd_bind('<<DropLeave>>',
                               lambda e: self.drop.configure(bg=CARD, fg=DIM))
        except Exception:
            pass

    def _on_drop(self, event):
        self.drop.configure(bg=CARD, fg=DIM)
        try:
            items = self.drop.tk.splitlist(event.data)
        except Exception:
            items = [event.data]
        self.add_files(list(items))

    def pick_files(self):
        got = filedialog.askopenfilenames(
            title='เลือกไฟล์ที่จะใส่เข้าแอดออน',
            filetypes=[('ไฟล์ที่รองรับ', '*.json *.bbmodel *.png *.tga *.ogg *.wav'),
                       ('ทุกไฟล์', '*.*')])
        if got:
            self.add_files(list(got))

    def pick_dir(self):
        d = filedialog.askdirectory(title='เลือกโฟลเดอร์ที่มีไฟล์อยู่')
        if d:
            self.add_files([d])

    def clear(self):
        self.paths = []
        self.project = forge.inspect([])
        self.current = None
        self._refresh_all()

    def add_files(self, paths):
        for p in paths:
            p = os.path.normpath(p.strip('{}'))
            if p and p not in self.paths:
                self.paths.append(p)
        try:
            pr = forge.inspect(self.paths)
        except Exception:
            messagebox.showerror('อ่านไฟล์ไม่สำเร็จ', traceback.format_exc())
            return
        pr.namespace = self.v_ns.get().strip() or 'mb'
        self.project = pr
        self.current = pr.entries[0] if pr.entries else None
        self._quiet = True
        self.v_name.set(pr.name)
        self._quiet = False
        self._refresh_all()

    def add(self, etype):
        e = self.project.add_entry(etype)
        self.current = e
        self._refresh_all()

    def _remove(self, e):
        if not self.project.remove_entry(e):
            messagebox.showinfo('ลบไม่ได้', 'ต้องเหลือชิ้นงานอย่างน้อยหนึ่งชิ้น')
            return
        if self.current is e:
            self.current = self.project.entries[0]
        self._refresh_all()

    # ============================================================== วาดใหม่

    def _refresh_all(self):
        self._draw_files()
        self._draw_list()
        self._draw_form()
        self._revalidate()

    def _on_head(self):
        if self._quiet:
            return
        self.project.namespace = self.v_ns.get().strip() or 'mb'
        self.project.name = self.v_name.get().strip() or 'Addon'
        self._revalidate()

    def _draw_files(self):
        for w in self.files.body.winfo_children():
            w.destroy()
        if not self.project.assets:
            tk.Label(self.files.body,
                     text='ยังไม่มีไฟล์\nลากโมเดล / เท็กซ์เจอร์ มาวางด้านบน',
                     bg=BG, fg=DIM, font=FONT, justify='center').pack(pady=20)
        for a in self.project.assets:
            f = tk.Frame(self.files.body, bg=CARD)
            f.pack(fill='x', pady=2)
            inner = tk.Frame(f, bg=CARD)
            inner.pack(fill='x', padx=8, pady=5)
            tk.Label(inner, text=os.path.basename(a.path), bg=CARD, fg=FG,
                     font=FONT_B, anchor='w').pack(fill='x')
            tk.Label(inner, text=a.label, bg=CARD, fg=DIM, font=FONT_S,
                     anchor='w', justify='left', wraplength=350).pack(fill='x')
        self.files.to_top()
        self.drop.configure(
            text=(DROP_IDLE if not self.paths
                  else 'ใส่มาแล้ว %d รายการ - ลากเพิ่มได้อีก' % len(self.paths))
            + '\n\n' + DROP_HINT)

    def _draw_list(self):
        for w in self.list.body.winfo_children():
            w.destroy()
        self.rows = {}
        for e in self.project.entries:
            sel = e is self.current
            bg = SEL if sel else CARD
            f = tk.Frame(self.list.body, bg=bg)
            f.pack(fill='x', pady=1)
            inner = tk.Frame(f, bg=bg)
            inner.pack(fill='x', padx=8, pady=5)
            lbl = tk.Label(inner, text=self._row_text(e), bg=bg,
                           fg=FG if sel else DIM, font=FONT_B if sel else FONT,
                           anchor='w')
            lbl.pack(side='left', fill='x', expand=True)
            tk.Button(inner, text='✕', command=lambda x=e: self._remove(x),
                      bg=bg, fg=DIM, font=FONT_S, relief='flat', bd=0,
                      activebackground=bg, activeforeground=ERR,
                      cursor='hand2').pack(side='right')
            for w in (f, inner, lbl):
                w.bind('<Button-1>', lambda ev, x=e: self._select(x))
            self.rows[id(e)] = lbl

    def _row_text(self, e):
        tag = 'ไอเทม' if e.etype == 'item' else 'เอนทิตี้'
        extra = forge.KIND_LABEL.get(e.kind, '') if e.etype == 'item' \
            else forge.ENTITY_PRESET_LABEL.get(e.preset, '')
        return '%s  %s   -  %s' % (tag, e.item_id, extra.split(' (')[0])

    def _select(self, e):
        self.current = e
        self._draw_list()
        self._draw_form()
        self._revalidate()

    # ============================================================== ฟอร์ม

    def _draw_form(self):
        b = self.form.body
        for w in b.winfo_children():
            w.destroy()
        e = self.current
        if e is None:
            tk.Label(b, text='ยังไม่มีชิ้นงาน', bg=CARD, fg=DIM,
                     font=FONT).pack(pady=30)
            return

        self.fv = {}

        def bind(var, attr, cast=str):
            def on(*a):
                if self._quiet:
                    return
                try:
                    setattr(e, attr, cast(var.get()))
                except (ValueError, TypeError):
                    pass
                if attr == 'item_id':
                    lbl = self.rows.get(id(e))
                    if lbl is not None:
                        lbl.configure(text=self._row_text(e))
                self._revalidate()
            var.trace_add('write', on)

        def head(text):
            tk.Label(b, text=text, bg=CARD, fg=ACCENT, font=FONT_B,
                     anchor='w').pack(fill='x', pady=(10, 3))

        def row(label, var, width=24, hint=''):
            f = tk.Frame(b, bg=CARD)
            f.pack(fill='x', pady=2)
            tk.Label(f, text=label, bg=CARD, fg=DIM, font=FONT_S, width=13,
                     anchor='w').pack(side='left')
            tk.Entry(f, textvariable=var, bg=BG, fg=FG, font=FONT, relief='flat',
                     insertbackground=FG, width=width).pack(side='left', ipady=3)
            if hint:
                tk.Label(f, text='  ' + hint, bg=CARD, fg=DIM,
                         font=FONT_S).pack(side='left')
            return f

        def combo(label, var, values, on_pick):
            f = tk.Frame(b, bg=CARD)
            f.pack(fill='x', pady=2)
            tk.Label(f, text=label, bg=CARD, fg=DIM, font=FONT_S, width=13,
                     anchor='w').pack(side='left')
            cb = ttk.Combobox(f, textvariable=var, state='readonly', width=34,
                              values=values, style='D.TCombobox', font=FONT_S)
            cb.pack(side='left')
            cb.bind('<<ComboboxSelected>>', lambda ev: (on_pick(), self._revalidate()))
            return f

        self._quiet = True

        # ---------------- ชื่อ
        head('ชิ้นงาน')
        v_id = tk.StringVar(value=e.item_id)
        row('ชื่อ id', v_id, 24, '(a-z 0-9 _)')
        bind(v_id, 'item_id', forge.slug)
        v_disp = tk.StringVar(value=e.display_name)
        row('ชื่อในเกม', v_disp, 24)
        bind(v_disp, 'display_name')

        v_type = tk.StringVar(value=forge.ENTRY_TYPE_LABEL[e.etype])

        def pick_type():
            for k, v in forge.ENTRY_TYPES:
                if v == v_type.get():
                    e.etype = k
            self._draw_list()
            self._draw_form()
        combo('เป็นอะไร', v_type, [v for _, v in forge.ENTRY_TYPES], pick_type)

        # ---------------- ไฟล์ที่ผูกไว้
        head('ไฟล์ที่ผูกกับชิ้นนี้')
        self._asset_pickers(b, e, combo)

        # ---------------- ตามประเภท
        if e.etype == 'item':
            self._item_form(b, e, head, row, combo, bind)
        else:
            self._entity_form(b, e, head, row, combo, bind)

        self._quiet = False
        self.form.to_top()

    # ------------------------------------------------------------ ไฟล์

    def _asset_pickers(self, b, e, combo):
        pr = self.project

        def picker(label, roles, attr):
            opts = [a for a in pr.assets if a.role in roles]
            names = [NONE_LABEL] + [os.path.basename(a.path) for a in opts]
            a = getattr(e, attr)
            var = tk.StringVar(value=os.path.basename(a.path) if a else NONE_LABEL)

            def pick():
                want = var.get()
                hit = next((x for x in opts
                            if os.path.basename(x.path) == want), None)
                setattr(e, attr, hit)
                self._draw_form()
            combo(label, var, names, pick)

        picker('โมเดล', ('geo', 'bbmodel'), 'geo')
        picker('เท็กซ์เจอร์', ('texture',), 'texture')
        picker('ไอคอน', ('icon', 'texture'), 'icon')

        anims = pr.all('animation')
        if anims:
            tk.Label(b, text='อนิเมชั่น (ติ๊กได้หลายไฟล์)', bg=CARD, fg=DIM,
                     font=FONT_S, anchor='w').pack(fill='x', pady=(6, 1))
            for a in anims:
                var = tk.BooleanVar(value=a in e.anims)
                hit = len(e.bone_names & set(a.bones)) if e.bone_names else 0
                note = ('  ตรงกับโมเดล %d bone' % hit) if hit else (
                    '  ไม่ตรงกับ bone ของโมเดลนี้' if e.bone_names else '')
                tk.Checkbutton(
                    b, text='   %s%s' % (os.path.basename(a.path), note),
                    variable=var, bg=CARD, fg=FG if hit else DIM, font=FONT_S,
                    selectcolor=BG, activebackground=CARD, activeforeground=FG,
                    relief='flat', highlightthickness=0, anchor='w',
                    command=lambda v=var, x=a: self._toggle_anim(e, x, v.get())
                ).pack(fill='x')

    def _toggle_anim(self, e, asset, on):
        if on and asset not in e.anims:
            e.anims.append(asset)
        elif not on and asset in e.anims:
            e.anims.remove(asset)
        self._revalidate()

    # ------------------------------------------------------------ ไอเทม

    def _item_form(self, b, e, head, row, combo, bind):
        head('ประเภทไอเทม')
        v_kind = tk.StringVar(value=forge.KIND_LABEL[e.kind])

        def pick_kind():
            for k, v, _ in forge.KINDS:
                if v == v_kind.get():
                    e.kind = k
            self._draw_list()
            self._draw_form()
        combo('ประเภท', v_kind, [v for _, v, _ in forge.KINDS], pick_kind)
        tk.Label(b, text='   ' + forge.KIND_DESC.get(e.kind, ''), bg=CARD, fg=DIM,
                 font=FONT_S, anchor='w', wraplength=430,
                 justify='left').pack(fill='x')

        if e.kind == 'cosmetic':
            v_slot = tk.StringVar(value=forge.SLOT_LABEL.get(e.slot, ''))

            def pick_slot():
                for k, v in forge.SLOTS:
                    if v == v_slot.get():
                        e.slot = k
            combo('ช่องที่ใส่', v_slot, [v for _, v in forge.SLOTS], pick_slot)

        if e.kind in ('cosmetic', 'player'):
            f = tk.Frame(b, bg=CARD)
            f.pack(fill='x', pady=4)
            for text, attr in (('ซ่อนเกราะเดิมในช่องนั้น', 'hide_armor_layer'),
                               ('เล่นอนิเมชั่นอัตโนมัติ', 'play_animation')):
                var = tk.BooleanVar(value=getattr(e, attr))
                tk.Checkbutton(f, text=text, variable=var, bg=CARD, fg=DIM,
                               font=FONT_S, selectcolor=BG, activebackground=CARD,
                               activeforeground=FG, relief='flat',
                               highlightthickness=0,
                               command=lambda v=var, a=attr: (
                                   setattr(e, a, v.get()), self._revalidate())
                               ).pack(side='left', padx=(0, 10))
        if e.kind == 'weapon':
            var = tk.BooleanVar(value=e.item_3d)
            tk.Checkbutton(b, text='โชว์โมเดล 3 มิติในมือ', variable=var, bg=CARD,
                           fg=DIM, font=FONT_S, selectcolor=BG,
                           activebackground=CARD, activeforeground=FG,
                           relief='flat', highlightthickness=0, anchor='w',
                           command=lambda: (setattr(e, 'item_3d', var.get()),
                                            self._revalidate())).pack(fill='x')

        if e.kind == 'power':
            head('พลัง')
            v_t = tk.StringVar(value=forge.POWER_TARGET_LABEL[e.power_target])

            def pick_t():
                for k, v in forge.POWER_TARGETS:
                    if v == v_t.get():
                        e.power_target = k
            combo('ทำงานเมื่อ', v_t, [v for _, v in forge.POWER_TARGETS], pick_t)

            tk.Label(b, text='   เอฟเฟกต์  (ชื่อ / กี่วินาที / ระดับ)', bg=CARD,
                     fg=DIM, font=FONT_S, anchor='w').pack(fill='x', pady=(4, 1))
            eff = list(e.power_effects) + [('', 10, 1)] * 3
            self._eff_vars = []
            for i in range(3):
                name, sec, lvl = eff[i]
                r = tk.Frame(b, bg=CARD)
                r.pack(fill='x', pady=1)
                vn = tk.StringVar(value=name)
                vs = tk.StringVar(value=str(sec))
                vl = tk.StringVar(value=str(lvl))
                cb = ttk.Combobox(r, textvariable=vn, width=18,
                                  style='D.TCombobox', font=FONT_S,
                                  values=[''] + forge.EFFECT_CHOICES)
                cb.pack(side='left', padx=(104, 4))
                for var, w in ((vs, 5), (vl, 4)):
                    tk.Entry(r, textvariable=var, bg=BG, fg=FG, font=FONT_S,
                             relief='flat', insertbackground=FG,
                             width=w).pack(side='left', padx=2, ipady=2)
                self._eff_vars.append((vn, vs, vl))
                cb.bind('<<ComboboxSelected>>', lambda ev: self._pull_effects(e))
                for var in (vn, vs, vl):
                    var.trace_add('write', lambda *a: self._pull_effects(e))

            v_cd = tk.StringVar(value=str(e.power_cooldown))
            row('คูลดาวน์ (วิ)', v_cd, 6)
            bind(v_cd, 'power_cooldown', lambda x: int(float(x or 0)))
            v_sd = tk.StringVar(value=e.power_sound)
            row('เสียง', v_sd, 20, 'เช่น random.orb')
            bind(v_sd, 'power_sound')

        # ---------------- ฟังก์ชัน
        head('ฟังก์ชันเสริม  (ติ๊กเปิดได้อิสระ)')
        for key, label, fields in forge.FUNCS:
            r = tk.Frame(b, bg=CARD)
            r.pack(fill='x', pady=1)
            on = tk.BooleanVar(value=key in e.funcs)
            cb = tk.Checkbutton(r, text=label, variable=on, bg=CARD, fg=FG,
                                font=FONT_S, selectcolor=BG, activebackground=CARD,
                                activeforeground=FG, relief='flat',
                                highlightthickness=0, width=22, anchor='w')
            cb.pack(side='left')

            entries = []
            for fk, flabel, default in fields:
                tk.Label(r, text=flabel, bg=CARD, fg=DIM,
                         font=FONT_S).pack(side='left', padx=(6, 2))
                cur = (e.funcs.get(key) or {}).get(fk, default)
                var = tk.StringVar(value=str(cur))
                if fk == 'slot' and key == 'enchant':
                    w = ttk.Combobox(r, textvariable=var, width=12, font=FONT_S,
                                     style='D.TCombobox',
                                     values=forge.ENCHANT_SLOTS, state='readonly')
                    w.pack(side='left')
                    w.bind('<<ComboboxSelected>>',
                           lambda ev, k=key: self._pull_func(e, k))
                else:
                    tk.Entry(r, textvariable=var, bg=BG, fg=FG, font=FONT_S,
                             relief='flat', insertbackground=FG,
                             width=7).pack(side='left', ipady=2)
                var.trace_add('write', lambda *a, k=key: self._pull_func(e, k))
                entries.append((fk, var))

            self.fv[key] = (on, entries)
            cb.configure(command=lambda k=key: self._pull_func(e, k))

    def _pull_func(self, e, key):
        if self._quiet:
            return
        on, entries = self.fv.get(key, (None, []))
        if on is None:
            return
        if on.get():
            e.funcs[key] = {fk: var.get() for fk, var in entries}
        else:
            e.funcs.pop(key, None)
        self._revalidate()

    def _pull_effects(self, e):
        if self._quiet:
            return
        out = []
        for vn, vs, vl in getattr(self, '_eff_vars', []):
            n = vn.get().strip()
            if not n:
                continue
            try:
                out.append((n, max(1, int(float(vs.get() or 10))),
                            max(1, int(float(vl.get() or 1)))))
            except ValueError:
                pass
        e.power_effects = out or [('speed', 10, 1)]
        self._revalidate()

    # ------------------------------------------------------------ เอนทิตี้

    def _entity_form(self, b, e, head, row, combo, bind):
        head('พฤติกรรม')
        v_p = tk.StringVar(value=forge.ENTITY_PRESET_LABEL[e.preset])

        def pick_p():
            for k, v, _ in forge.ENTITY_PRESETS:
                if v == v_p.get():
                    e.preset = k
            self._draw_list()
            self._draw_form()
        combo('แบบ', v_p, [v for _, v, _ in forge.ENTITY_PRESETS], pick_p)
        desc = dict((k, d) for k, _, d in forge.ENTITY_PRESETS)[e.preset]
        tk.Label(b, text='   ' + desc, bg=CARD, fg=DIM, font=FONT_S, anchor='w',
                 wraplength=430, justify='left').pack(fill='x')

        head('ค่าตัวเลข')
        for label, attr, cast, width in (
                ('เลือด', 'health', float, 8),
                ('ความเร็ว', 'speed', float, 8),
                ('แรงโจมตี', 'attack', float, 8),
                ('ขนาด', 'scale', float, 8),
                ('กว้าง (บล็อก)', 'box_w', float, 8),
                ('สูง (บล็อก)', 'box_h', float, 8)):
            if attr == 'attack' and e.preset != 'hostile':
                continue
            if attr in ('speed',) and e.preset == 'decor':
                continue
            var = tk.StringVar(value=str(getattr(e, attr)))
            row(label, var, width)
            bind(var, attr, cast)

        var = tk.BooleanVar(value=e.spawn_egg)
        tk.Checkbutton(b, text='มีไข่เรียก (spawn egg) ในกล่องไอเทม',
                       variable=var, bg=CARD, fg=DIM, font=FONT_S, selectcolor=BG,
                       activebackground=CARD, activeforeground=FG, relief='flat',
                       highlightthickness=0, anchor='w',
                       command=lambda: (setattr(e, 'spawn_egg', var.get()),
                                        self._revalidate())).pack(fill='x', pady=4)

    # ============================================================== ตรวจ

    def _revalidate(self):
        if self._quiet:
            return
        pr = self.project
        pr.namespace = self.v_ns.get().strip() or 'mb'
        pr.name = self.v_name.get().strip() or 'Addon'

        self.msg.configure(state='normal')
        self.msg.delete('1.0', 'end')
        if not pr.assets and len(pr.entries) <= 1 and not self.paths:
            self.msg.insert('end', 'ลากไฟล์โมเดล (.geo.json หรือ .bbmodel) '
                                   'กับเท็กซ์เจอร์ (.png) มาวางเพื่อเริ่ม\n', 'info')
        else:
            probs = pr.problems()
            for lvl, m in pr.notes:
                self.msg.insert('end', '  • %s\n' % m, lvl)
            for lvl, m in probs:
                self.msg.insert('end', '  [%s] %s\n'
                                % ('ต้องแก้' if lvl == 'error' else 'ระวัง', m), lvl)
            if not probs:
                self.msg.insert('end',
                                '  พร้อมสร้าง - ชิ้นงาน %d ชิ้น กดปุ่มขวาล่างได้เลย\n'
                                % len(pr.entries), 'ok')
        self.msg.configure(state='disabled')

        blocked = any(l == 'error' for l, _ in pr.problems())
        self.btn.configure(state='disabled' if (blocked or self.building)
                           else 'normal')
        ids = ', '.join(e.full_id for e in pr.entries[:3])
        self.status.configure(text='จะได้:  %s%s'
                              % (ids, ' ...' if len(pr.entries) > 3 else ''))

    # ============================================================== สร้าง

    def open_out(self):
        d = self.cfg['out_dir']
        os.makedirs(d, exist_ok=True)
        try:
            os.startfile(d)
        except Exception:
            messagebox.showinfo('โฟลเดอร์ผลลัพธ์', d)

    def do_build(self):
        if self.building or not self.project.entries:
            return
        self.building = True
        self.btn.configure(state='disabled', text='กำลังสร้าง...')
        threading.Thread(target=self._worker, daemon=True).start()

    def _worker(self):
        try:
            out = self.cfg['out_dir']
            os.makedirs(out, exist_ok=True)
            path = self.project.write(out, log=lambda s: self.logq.put(('log', s)))
            # ตรวจซ้ำอีกรอบกับของที่เพิ่งเขียนจริง ๆ ว่าไม่มีอะไรชี้ไปหาไฟล์ที่ไม่มี
            try:
                import importlib
                checker = importlib.import_module('ตรวจแอดออน')
                rep = checker.check(os.path.join(out, self.project.name))
                for lvl, where, msg in rep.rows:
                    self.logq.put(('check', (lvl, '%s : %s' % (where, msg))))
                if not rep.rows:
                    self.logq.put(('check', ('ok', 'ตรวจแล้วไม่มีอะไรชี้ไปหาไฟล์ที่ไม่มี')))
            except Exception:
                pass
            self.logq.put(('done', path))
        except Exception:
            self.logq.put(('fail', traceback.format_exc()))

    def _pump(self):
        try:
            while True:
                kind, payload = self.logq.get_nowait()
                if kind == 'log':
                    self.status.configure(text=payload)
                elif kind == 'check':
                    lvl, text = payload
                    self.msg.configure(state='normal')
                    self.msg.insert('end', '  [ตรวจหลังสร้าง] %s\n' % text, lvl)
                    self.msg.see('end')
                    self.msg.configure(state='disabled')
                elif kind == 'done':
                    self.building = False
                    self.btn.configure(state='normal', text='สร้างแอดออน')
                    self.status.configure(text='สร้างเสร็จ: ' + payload)
                    if messagebox.askyesno(
                            'สร้างเสร็จแล้ว',
                            'ได้ไฟล์:\n%s\n\nดับเบิลคลิกไฟล์นี้เพื่อนำเข้าเกม\n'
                            'แล้วเปิดทั้ง BP และ RP ในหน้าตั้งค่าโลก\n\n'
                            'เปิดโฟลเดอร์เลยไหม' % payload):
                        self.open_out()
                elif kind == 'fail':
                    self.building = False
                    self.btn.configure(state='normal', text='สร้างแอดออน')
                    messagebox.showerror('สร้างไม่สำเร็จ', payload)
        except queue.Empty:
            pass
        self.win.after(80, self._pump)

    def save(self):
        save_cfg(self.cfg)
