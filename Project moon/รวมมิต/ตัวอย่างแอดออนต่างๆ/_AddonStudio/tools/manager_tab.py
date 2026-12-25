# -*- coding: utf-8 -*-
"""แท็บ "รวมแอดออน" ของ Addon Studio

สแกนคลังแอดออนทั้งหมด บอกว่ามีอะไรบ้าง แต่ละตัวใส่อะไรเข้าเกม
ติ๊กเลือกที่อยากใช้ แล้วกดสร้างเป็น .mcaddon ไฟล์เดียว
ระหว่างทางจะแก้ UUID ที่ชนกันและ manifest ที่ผิดให้เอง

ของต้นฉบับในคลังไม่ถูกแก้ไขเลยสักไฟล์ - ทุกอย่างเขียนลงโฟลเดอร์ผลลัพธ์
"""
import io
import json
import os
import queue
import sys
import threading
import traceback

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

import catalog                                                 # noqa: E402
import builder                                                 # noqa: E402

CFG_PATH = os.path.join(ROOT, 'tools', 'config.json')

# โทนสีเดียวกับ Wardrobe Manager
BG, CARD, FG, DIM = '#0d1117', '#161b22', '#e6edf3', '#8b949e'
LINE = '#30363d'
OK, WARN, ERR, ACCENT = '#5aac44', '#d29922', '#f38ba8', '#00d4ff'
SEL = '#1f2937'

FONT = ('Segoe UI', 10)
FONT_B = ('Segoe UI', 10, 'bold')
FONT_H = ('Segoe UI', 13, 'bold')
FONT_S = ('Segoe UI', 9)
MONO = ('Consolas', 9)

CAT_COLOR = {
    'model': '#c792ea', 'clothes': '#82aaff', 'accessory': '#89ddff',
    'weapon': '#f78c6c', 'power': '#c3e88d', 'menu': '#ffcb6b', 'other': DIM,
}


# ------------------------------------------------------------------ config

def default_roots():
    """คลังที่จะสแกน - ค่าเริ่มต้นคือโฟลเดอร์แม่ของเครื่องมือนี้ + เพื่อนบ้าน"""
    lib = os.path.dirname(ROOT)                 # ...\ตัวอย่างแอดออนต่างๆ
    base = os.path.dirname(lib)                 # ...\Project moon
    out = [lib]
    for name in ('ตัวอย่างที่ 2', 'Epic Fight', 'Addon general', 'magic book',
                 'Wing', 'Weapon'):
        d = os.path.join(base, name)
        if os.path.isdir(d):
            out.append(d)
    return out


DEFAULT_CFG = {
    'roots': None,                 # None = ใช้ default_roots()
    'selected': [],
    'category_override': {},
    'out_dir': None,
    'pack_name': 'ชุดรวมแอดออน',
    'fix_uuid': True,
    'fix_manifest': True,
    'show_backup': False,
}


def load_cfg():
    cfg = dict(DEFAULT_CFG)
    try:
        with io.open(CFG_PATH, encoding='utf-8-sig') as f:
            cfg.update(json.load(f))
    except Exception:
        pass
    if not cfg.get('roots'):
        cfg['roots'] = default_roots()
    if not cfg.get('out_dir'):
        cfg['out_dir'] = os.path.join(ROOT, 'ผลลัพธ์')
    return cfg


def save_cfg(cfg):
    try:
        os.makedirs(os.path.dirname(CFG_PATH), exist_ok=True)
        with io.open(CFG_PATH, 'w', encoding='utf-8') as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


# ------------------------------------------------------------------ widgets

def hline(parent):
    f = tk.Frame(parent, bg=LINE, height=1)
    f.pack(fill='x', pady=6)
    return f


class Scroller(tk.Frame):
    """กรอบที่เลื่อนได้ - ใส่อะไรลงไปก็ได้ผ่าน .body"""

    def __init__(self, parent, **kw):
        tk.Frame.__init__(self, parent, bg=BG, **kw)
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, bd=0)
        self.bar = tk.Scrollbar(self, orient='vertical', command=self.canvas.yview)
        self.body = tk.Frame(self.canvas, bg=BG)
        self._win = self.canvas.create_window((0, 0), window=self.body, anchor='nw')
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.canvas.pack(side='left', fill='both', expand=True)
        self.bar.pack(side='right', fill='y')
        self.body.bind('<Configure>', self._on_body)
        self.canvas.bind('<Configure>', self._on_canvas)
        for w in (self.canvas, self.body):
            w.bind('<Enter>', lambda e: self._bind_wheel(True))
            w.bind('<Leave>', lambda e: self._bind_wheel(False))

    def _on_body(self, e):
        self.canvas.configure(scrollregion=self.canvas.bbox('all'))

    def _on_canvas(self, e):
        self.canvas.itemconfigure(self._win, width=e.width)

    def _bind_wheel(self, on):
        if on:
            self.canvas.bind_all('<MouseWheel>', self._wheel)
        else:
            self.canvas.unbind_all('<MouseWheel>')

    def _wheel(self, e):
        self.canvas.yview_scroll(int(-e.delta / 120), 'units')

    def to_top(self):
        self.canvas.yview_moveto(0)


# ------------------------------------------------------------------ app

class ManagerTab(object):
    """หน้า "รวมแอดออน" - ฝังลงในเฟรมที่ส่งเข้ามา"""

    def __init__(self, parent, win):
        self.frame = parent
        self.win = win
        self.cfg = load_cfg()
        self.addons = []
        self.vars = {}
        self.rows = {}
        self.current = None
        self.logq = queue.Queue()
        self._loaded = False

        self._build_ui()
        self.win.after(80, self._pump)

    def ensure_loaded(self):
        """สแกนครั้งแรกตอนที่ผู้ใช้เปิดแท็บนี้จริง ๆ (เปิดโปรแกรมจะได้ไม่ช้า)"""
        if not self._loaded:
            self._loaded = True
            self.refresh()

    # ---------------------------------------------------------- ui skeleton

    def _build_ui(self):
        top = tk.Frame(self.frame, bg=BG)
        top.pack(fill='x', padx=14, pady=(12, 6))

        tk.Label(top, text='ตัวจัดแอดออน', bg=BG, fg=FG, font=FONT_H).pack(side='left')
        tk.Label(top, text='  เลือกของที่อยากเอาเข้าเกม แล้วกดสร้างเป็นชุดเดียว',
                 bg=BG, fg=DIM, font=FONT_S).pack(side='left', pady=(4, 0))

        self.btn_refresh = tk.Button(top, text='สแกนใหม่', command=self.refresh,
                                     bg=CARD, fg=FG, font=FONT, relief='flat',
                                     activebackground=SEL, activeforeground=FG,
                                     padx=12, pady=3, cursor='hand2')
        self.btn_refresh.pack(side='right')
        tk.Button(top, text='โฟลเดอร์คลัง...', command=self.edit_roots,
                  bg=CARD, fg=DIM, font=FONT, relief='flat',
                  activebackground=SEL, activeforeground=FG,
                  padx=12, pady=3, cursor='hand2').pack(side='right', padx=6)

        # ---- filter bar
        bar = tk.Frame(self.frame, bg=BG)
        bar.pack(fill='x', padx=14)

        tk.Label(bar, text='ค้นหา', bg=BG, fg=DIM, font=FONT).pack(side='left')
        self.q = tk.StringVar()
        self.q.trace_add('write', lambda *a: self.render_list())
        e = tk.Entry(bar, textvariable=self.q, bg=CARD, fg=FG, font=FONT,
                     relief='flat', insertbackground=FG, width=24)
        e.pack(side='left', padx=(6, 16), ipady=4)

        tk.Label(bar, text='หมวด', bg=BG, fg=DIM, font=FONT).pack(side='left')
        self.cat = tk.StringVar(value='ทั้งหมด')
        names = ['ทั้งหมด'] + [v for _, v, _ in catalog.CATEGORIES]
        style = ttk.Style()
        try:
            style.theme_use('clam')
        except Exception:
            pass
        style.configure('D.TCombobox', fieldbackground=CARD, background=CARD,
                        foreground=FG, arrowcolor=FG, bordercolor=LINE,
                        lightcolor=CARD, darkcolor=CARD, selectbackground=CARD,
                        selectforeground=FG, padding=4)
        style.map('D.TCombobox', fieldbackground=[('readonly', CARD)],
                  foreground=[('readonly', FG)],
                  selectbackground=[('readonly', CARD)],
                  selectforeground=[('readonly', FG)])
        self.win.option_add('*TCombobox*Listbox.background', CARD)
        self.win.option_add('*TCombobox*Listbox.foreground', FG)
        self.win.option_add('*TCombobox*Listbox.selectBackground', SEL)
        self.win.option_add('*TCombobox*Listbox.selectForeground', FG)
        cb = ttk.Combobox(bar, textvariable=self.cat, values=names, width=16,
                          state='readonly', style='D.TCombobox', font=FONT)
        cb.pack(side='left', padx=(6, 16))
        cb.bind('<<ComboboxSelected>>', lambda e: self.render_list())

        self.show_backup = tk.BooleanVar(value=self.cfg.get('show_backup', False))
        tk.Checkbutton(bar, text='แสดงตัวสำรอง / ตัวซ้ำ', variable=self.show_backup,
                       command=self.render_list, bg=BG, fg=DIM, font=FONT,
                       selectcolor=CARD, activebackground=BG, activeforeground=FG,
                       relief='flat', highlightthickness=0).pack(side='left')

        for text, fn in (('เลือกทั้งหมด', lambda: self.bulk(True)),
                         ('ล้างที่เลือก', lambda: self.bulk(False))):
            tk.Button(bar, text=text, command=fn, bg=CARD, fg=DIM, font=FONT_S,
                      relief='flat', activebackground=SEL, activeforeground=FG,
                      padx=10, pady=2, cursor='hand2').pack(side='right', padx=3)

        # ---- middle: list + detail
        mid = tk.Frame(self.frame, bg=BG)
        mid.pack(fill='both', expand=True, padx=14, pady=8)

        left = tk.Frame(mid, bg=BG)
        left.pack(side='left', fill='both', expand=True)
        self.list = Scroller(left)
        self.list.pack(fill='both', expand=True)

        right = tk.Frame(mid, bg=CARD, width=340)
        right.pack(side='right', fill='y', padx=(12, 0))
        right.pack_propagate(False)
        self.detail = Scroller(right)
        self.detail.configure(bg=CARD)
        self.detail.canvas.configure(bg=CARD)
        self.detail.body.configure(bg=CARD)
        self.detail.pack(fill='both', expand=True, padx=12, pady=12)

        # ---- conflicts
        cf = tk.Frame(self.frame, bg=BG)
        cf.pack(fill='x', padx=14)
        self.conf_title = tk.Label(cf, text='ปัญหาเมื่อเปิดใช้พร้อมกัน',
                                   bg=BG, fg=DIM, font=FONT_B)
        self.conf_title.pack(anchor='w')
        self.conf = tk.Text(cf, height=5, bg=CARD, fg=DIM, font=MONO, relief='flat',
                            wrap='word', padx=10, pady=8)
        self.conf.pack(fill='x', pady=(4, 0))
        self.conf.tag_configure('error', foreground=ERR)
        self.conf.tag_configure('warn', foreground=WARN)
        self.conf.tag_configure('ok', foreground=OK)
        self.conf.configure(state='disabled')

        # ---- bottom bar
        bot = tk.Frame(self.frame, bg=BG)
        bot.pack(fill='x', padx=14, pady=10)

        tk.Label(bot, text='ชื่อชุด', bg=BG, fg=DIM, font=FONT).pack(side='left')
        self.pack_name = tk.StringVar(value=self.cfg.get('pack_name', 'ชุดรวมแอดออน'))
        tk.Entry(bot, textvariable=self.pack_name, bg=CARD, fg=FG, font=FONT,
                 relief='flat', insertbackground=FG,
                 width=20).pack(side='left', padx=(6, 14), ipady=4)

        self.fix_uuid = tk.BooleanVar(value=self.cfg.get('fix_uuid', True))
        self.fix_manifest = tk.BooleanVar(value=self.cfg.get('fix_manifest', True))
        for text, var, tip in (('แก้ UUID ที่ชนกัน', self.fix_uuid, ''),
                               ('แก้ manifest ที่ผิด', self.fix_manifest, '')):
            tk.Checkbutton(bot, text=text, variable=var, bg=BG, fg=DIM, font=FONT_S,
                           selectcolor=CARD, activebackground=BG, activeforeground=FG,
                           relief='flat', highlightthickness=0).pack(side='left', padx=4)

        self.btn_build = tk.Button(bot, text='สร้าง .mcaddon', command=self.do_build,
                                   bg=ACCENT, fg='#04212b', font=FONT_B, relief='flat',
                                   activebackground='#59e6ff', padx=18, pady=6,
                                   cursor='hand2')
        self.btn_build.pack(side='right')
        tk.Button(bot, text='เปิดโฟลเดอร์ผลลัพธ์', command=self.open_out,
                  bg=CARD, fg=DIM, font=FONT, relief='flat',
                  activebackground=SEL, activeforeground=FG,
                  padx=12, pady=6, cursor='hand2').pack(side='right', padx=8)

        self.status = tk.Label(self.frame, text='', bg=BG, fg=DIM, font=FONT_S,
                               anchor='w')
        self.status.pack(fill='x', padx=14, pady=(0, 8))

    # ---------------------------------------------------------- data

    def refresh(self):
        self.say('กำลังสแกน...')
        self.win.update_idletasks()
        try:
            self.addons = catalog.scan(self.cfg['roots'])
        except Exception:
            messagebox.showerror('สแกนไม่สำเร็จ', traceback.format_exc())
            self.addons = []
        ov = self.cfg.get('category_override') or {}
        for a in self.addons:
            if a['key'] in ov:
                a['category'] = ov[a['key']]
        chosen = set(self.cfg.get('selected') or [])
        self.vars = {a['key']: tk.BooleanVar(value=a['key'] in chosen)
                     for a in self.addons}
        for v in self.vars.values():
            v.trace_add('write', lambda *a: self.on_toggle())
        self.render_list()

    def visible(self):
        q = self.q.get().strip().lower()
        want = self.cat.get()
        out = []
        for a in self.addons:
            hide = a['is_backup'] or a['in_world'] or a.get('dup_of')
            if hide and not self.show_backup.get():
                if not self.vars[a['key']].get():
                    continue
            if want != 'ทั้งหมด' and catalog.CAT_LABEL[a['category']] != want:
                continue
            if q:
                blob = ' '.join([a['name'], a['id'],
                                 ' '.join(i['id'] or '' for i in a['items'])]).lower()
                if q not in blob:
                    continue
            out.append(a)
        return out

    # ---------------------------------------------------------- list render

    def render_list(self):
        for w in self.list.body.winfo_children():
            w.destroy()
        self.rows = {}
        cur = None
        items = self.visible()
        for a in items:
            if a['category'] != cur:
                cur = a['category']
                head = tk.Frame(self.list.body, bg=BG)
                head.pack(fill='x', pady=(10, 2))
                tk.Label(head, text='● ' + catalog.CAT_LABEL[cur], bg=BG,
                         fg=CAT_COLOR.get(cur, DIM), font=FONT_B).pack(side='left')
                desc = dict((k, d) for k, _, d in catalog.CATEGORIES)[cur]
                tk.Label(head, text='  ' + desc, bg=BG, fg=DIM,
                         font=FONT_S).pack(side='left')
            self.rows[a['key']] = self._row(a)
        if not items:
            tk.Label(self.list.body, text='ไม่มีรายการที่ตรงกับตัวกรอง',
                     bg=BG, fg=DIM, font=FONT).pack(pady=30)
        self.list.to_top()
        self.on_toggle()
        keep = self.current if self.current in items else (items[0] if items else None)
        if keep is not None:
            self.show_detail(keep)
        hidden = len(self.addons) - len(items)
        self.say('แสดง %d รายการ  จากทั้งหมด %d ใน %d โฟลเดอร์คลัง%s'
                 % (len(items), len(self.addons), len(self.cfg['roots']),
                    '   (ซ่อนตัวสำรอง/ตัวซ้ำ %d)' % hidden if hidden > 0
                    and not self.show_backup.get() else ''))

    def _row(self, a):
        f = tk.Frame(self.list.body, bg=CARD)
        f.pack(fill='x', pady=2)
        inner = tk.Frame(f, bg=CARD)
        inner.pack(fill='x', padx=10, pady=7)

        cb = tk.Checkbutton(inner, variable=self.vars[a['key']], bg=CARD,
                            activebackground=CARD, selectcolor=CARD,
                            relief='flat', highlightthickness=0, cursor='hand2')
        cb.pack(side='left')

        txt = tk.Frame(inner, bg=CARD)
        txt.pack(side='left', fill='x', expand=True, padx=(6, 0))

        line1 = tk.Frame(txt, bg=CARD)
        line1.pack(fill='x')
        tk.Label(line1, text=a['name'], bg=CARD, fg=FG, font=FONT_B).pack(side='left')
        if a['is_backup'] or a['in_world']:
            tk.Label(line1, text='  สำรอง/ตัวอย่าง', bg=CARD, fg=WARN,
                     font=FONT_S).pack(side='left')
        if a.get('dup_of'):
            tk.Label(line1, text='  ≡ เนื้อหาซ้ำกับ ' + a['dup_of'], bg=CARD,
                     fg=DIM, font=FONT_S).pack(side='left')
        errs = [1 for lvl, _ in a['problems'] if lvl == 'error']
        if errs:
            tk.Label(line1, text='  ● มีปัญหา', bg=CARD, fg=ERR,
                     font=FONT_S).pack(side='left')

        tk.Label(txt, text=self._summary(a), bg=CARD, fg=DIM, font=FONT_S,
                 anchor='w', justify='left').pack(fill='x')

        for w in (f, inner, txt, line1):
            w.bind('<Button-1>', lambda e, x=a: self.show_detail(x))
        for w in txt.winfo_children() + line1.winfo_children():
            w.bind('<Button-1>', lambda e, x=a: self.show_detail(x))
        return f

    def _summary(self, a):
        bits = []
        if a['items']:
            bits.append('ไอเทม %d' % len(a['items']))
        if a['attachables']:
            bits.append('โมเดลสวม %d' % len(a['attachables']))
        if a['attach_points']:
            bits.append('เกาะ: ' + ', '.join(
                catalog.BONE_TH.get(b, b) for b in a['attach_points'][:4]))
        if a['has_scripts']:
            bits.append('สคริปต์')
        if a['particles']:
            bits.append('พาร์ทิเคิล')
        if a['overrides_player']:
            bits.append('ทับไฟล์ player')
        return a['key'] + '   •   ' + (', '.join(bits) or 'ไม่มีเนื้อหาที่อ่านออก')

    # ---------------------------------------------------------- detail

    def show_detail(self, a):
        self.current = a
        b = self.detail.body
        for w in b.winfo_children():
            w.destroy()

        def lab(text, fg=FG, font=FONT, pady=0):
            tk.Label(b, text=text, bg=CARD, fg=fg, font=font, anchor='w',
                     justify='left', wraplength=290).pack(fill='x', pady=pady)

        lab(a['name'], FG, FONT_H)
        lab(a['key'], DIM, FONT_S, (0, 2))
        if a.get('dup_of'):
            lab('เนื้อหาเหมือนกับ ' + a['dup_of'] + ' เป๊ะ - เลือกอันเดียวพอ',
                WARN, FONT_S, (0, 6))

        row = tk.Frame(b, bg=CARD)
        row.pack(fill='x', pady=(0, 8))
        tk.Label(row, text='หมวด', bg=CARD, fg=DIM, font=FONT_S).pack(side='left')
        var = tk.StringVar(value=catalog.CAT_LABEL[a['category']])
        cb = ttk.Combobox(row, textvariable=var, state='readonly', width=16,
                          values=[v for _, v, _ in catalog.CATEGORIES],
                          style='D.TCombobox', font=FONT_S)
        cb.pack(side='left', padx=6)

        def on_cat(e):
            for k, v, _ in catalog.CATEGORIES:
                if v == var.get():
                    a['category'] = k
                    self.cfg.setdefault('category_override', {})[a['key']] = k
                    save_cfg(self.cfg)
                    self.render_list()
                    return
        cb.bind('<<ComboboxSelected>>', on_cat)

        hline(b)
        lab('สิ่งที่ใส่เข้าเกม', ACCENT, FONT_B, (0, 4))
        if a['items']:
            for it in a['items'][:14]:
                nm = it.get('name') or ''
                lab('  • %s%s' % (it['id'], '  (%s)' % nm if nm else ''), FG, FONT_S)
        if a['attachables']:
            lab('  โมเดลสวมทับ: ' + ', '.join(a['attachables'][:8]), DIM, FONT_S)
        if a['entities']:
            lab('  เอนทิตี้: ' + ', '.join(a['entities'][:8]), DIM, FONT_S)
        if a['overrides_player']:
            lab('  ทับไฟล์ player: ' + ', '.join(a['overrides_player']), WARN, FONT_S)
        if not (a['items'] or a['attachables'] or a['entities']):
            lab('  (ไม่พบไอเทมหรือโมเดล)', DIM, FONT_S)

        hline(b)
        lab('จุดที่เกาะบนตัวผู้เล่น', ACCENT, FONT_B, (0, 4))
        if a['attach_points']:
            for p in a['attach_points']:
                th = catalog.BONE_TH.get(p, p)
                good = p == catalog.DYNAMIC_BIND or p in catalog.EPICFIGHT_MOUNTS
                lab('  %s %s (%s)' % ('✔' if good else '✖', th, p),
                    OK if good else ERR, FONT_S)
            if a['epicfight_missing']:
                lab('  ✖ = โมเดล Epic Fight ไม่มี bone นี้ ของจะหลุดไปกองที่เท้า',
                    ERR, FONT_S)
            else:
                lab('  ใช้กับโมเดล Epic Fight ที่แก้แล้วได้ทั้งหมด', OK, FONT_S)
        else:
            lab('  ไม่เกาะกระดูก - ลอยตามไอเทมที่ถืออยู่', DIM, FONT_S)

        packs = a['packs']
        hline(b)
        lab('แพ็กข้างใน', ACCENT, FONT_B, (0, 4))
        for p in packs:
            lab('  [%s] %s   ไฟล์ %d' % (p['kind'], p['name'], p['file_count']),
                FG, FONT_S)
            lab('       uuid %s' % p['uuid'], DIM, FONT_S)
            if p['dep_modules']:
                lab('       ใช้ API: ' + ', '.join(p['dep_modules']), DIM, FONT_S)
            if p['min_engine']:
                lab('       ต้องใช้เกม >= %s'
                    % '.'.join(str(x) for x in p['min_engine']), DIM, FONT_S)

        if a['problems']:
            hline(b)
            lab('ปัญหาของแอดออนนี้', WARN, FONT_B, (0, 4))
            for lvl, msg in a['problems']:
                lab('  • ' + msg, ERR if lvl == 'error' else WARN, FONT_S)
        self.detail.to_top()

    # ---------------------------------------------------------- selection

    def bulk(self, on):
        for a in self.visible():
            self.vars[a['key']].set(on)

    def on_toggle(self):
        chosen = [a for a in self.addons if self.vars.get(a['key']) and
                  self.vars[a['key']].get()]
        self.cfg['selected'] = [a['key'] for a in chosen]

        for aid, row in self.rows.items():
            on = self.vars[aid].get()
            bg = SEL if on else CARD
            self._paint(row, bg)

        self.conf.configure(state='normal')
        self.conf.delete('1.0', 'end')
        if not chosen:
            self.conf.insert('end', 'ยังไม่ได้เลือกอะไรเลย - ติ๊กช่องหน้ารายการที่อยากใช้\n', 'warn')
        else:
            probs = catalog.conflicts(chosen)
            errs = [p for p in probs if p[0] == 'error']
            warns = [p for p in probs if p[0] != 'error']
            head = 'เลือกไว้ %d แอดออน  •  ' % len(chosen)
            if not probs:
                self.conf.insert('end', head + 'ไม่พบปัญหา ใช้ร่วมกันได้เลย\n', 'ok')
            else:
                self.conf.insert(
                    'end', head + 'พบ %d เรื่องต้องแก้ / %d เรื่องต้องระวัง\n'
                    % (len(errs), len(warns)),
                    'error' if errs else 'warn')
                fixable = self.fix_uuid.get()
                for lvl, title, detail in probs[:60]:
                    auto = ''
                    if fixable and 'UUID' in title:
                        auto = '  → ตอนสร้างชุดจะออก UUID ใหม่ให้อัตโนมัติ'
                    self.conf.insert('end', '  [%s] %s : %s%s\n'
                                     % ('ต้องแก้' if lvl == 'error' else 'ระวัง',
                                        title, detail.replace('\n', ' '), auto), lvl)
        self.conf.configure(state='disabled')

    def _paint(self, w, bg):
        try:
            w.configure(bg=bg)
        except Exception:
            pass
        for c in w.winfo_children():
            if isinstance(c, (tk.Frame, tk.Label, tk.Checkbutton)):
                try:
                    c.configure(bg=bg)
                    if isinstance(c, tk.Checkbutton):
                        c.configure(selectcolor=bg, activebackground=bg)
                except Exception:
                    pass
                self._paint(c, bg)

    # ---------------------------------------------------------- roots

    def edit_roots(self):
        win = tk.Toplevel(self.win)
        win.title('โฟลเดอร์คลังที่จะสแกน')
        win.configure(bg=BG)
        win.geometry('640x360')
        win.transient(self.win)

        lb = tk.Listbox(win, bg=CARD, fg=FG, font=FONT, relief='flat',
                        selectbackground=SEL, highlightthickness=0)
        lb.pack(fill='both', expand=True, padx=12, pady=12)
        for r in self.cfg['roots']:
            lb.insert('end', r)

        bar = tk.Frame(win, bg=BG)
        bar.pack(fill='x', padx=12, pady=(0, 12))

        def add():
            d = filedialog.askdirectory(title='เลือกโฟลเดอร์คลังแอดออน')
            if d:
                lb.insert('end', os.path.normpath(d))

        def rm():
            for i in reversed(lb.curselection()):
                lb.delete(i)

        def apply():
            self.cfg['roots'] = list(lb.get(0, 'end'))
            save_cfg(self.cfg)
            win.destroy()
            self.refresh()

        for text, fn, col in (('เพิ่ม', add, CARD), ('เอาออก', rm, CARD),
                              ('ใช้ค่านี้', apply, ACCENT)):
            tk.Button(bar, text=text, command=fn, bg=col,
                      fg='#04212b' if col == ACCENT else FG, font=FONT,
                      relief='flat', padx=14, pady=4,
                      cursor='hand2').pack(side='right', padx=4)

    # ---------------------------------------------------------- build

    def open_out(self):
        d = self.cfg['out_dir']
        os.makedirs(d, exist_ok=True)
        try:
            os.startfile(d)
        except Exception:
            messagebox.showinfo('โฟลเดอร์ผลลัพธ์', d)

    def do_build(self):
        chosen = [a for a in self.addons if self.vars[a['key']].get()]
        if not chosen:
            messagebox.showwarning('ยังไม่ได้เลือก',
                                   'ติ๊กเลือกแอดออนที่อยากใช้ก่อนนะ')
            return
        models = [a for a in chosen if a['overrides_player']]
        if len(models) > 1:
            ok = messagebox.askyesno(
                'โมเดลตัวละครชนกัน',
                'เลือกโมเดลที่ทับไฟล์ player ไว้ %d ตัว:\n\n%s\n\n'
                'ในเกมจะได้ผลแค่ตัวที่อยู่บนสุดตัวเดียว\nสร้างต่อเลยไหม'
                % (len(models), '\n'.join('  • ' + a['name'] for a in models)))
            if not ok:
                return

        self.cfg['pack_name'] = self.pack_name.get().strip() or 'ชุดรวมแอดออน'
        self.cfg['fix_uuid'] = self.fix_uuid.get()
        self.cfg['fix_manifest'] = self.fix_manifest.get()
        self.cfg['show_backup'] = self.show_backup.get()
        save_cfg(self.cfg)

        self.btn_build.configure(state='disabled', text='กำลังสร้าง...')
        t = threading.Thread(target=self._build_worker, args=(chosen,), daemon=True)
        t.start()

    def _build_worker(self, chosen):
        try:
            os.makedirs(self.cfg['out_dir'], exist_ok=True)
            path = builder.build(
                chosen, self.cfg['out_dir'], self.cfg['pack_name'],
                fix_uuid=self.fix_uuid.get(),
                fix_manifest=self.fix_manifest.get(),
                log=lambda s: self.logq.put(('log', s)))
            self.logq.put(('done', path))
        except Exception:
            self.logq.put(('fail', traceback.format_exc()))

    def _pump(self):
        try:
            while True:
                kind, payload = self.logq.get_nowait()
                if kind == 'log':
                    self.say(payload.strip())
                elif kind == 'done':
                    self.btn_build.configure(state='normal', text='สร้าง .mcaddon')
                    self.say('สร้างเสร็จ: ' + payload)
                    if messagebox.askyesno(
                            'สร้างเสร็จแล้ว',
                            'ได้ไฟล์:\n%s\n\nดับเบิลคลิกไฟล์นี้เพื่อนำเข้าเกม\n'
                            'อย่าลืมอ่าน "อ่านก่อน - ลำดับแพ็ก.txt" ในโฟลเดอร์เดียวกัน\n\n'
                            'เปิดโฟลเดอร์เลยไหม' % payload):
                        self.open_out()
                elif kind == 'fail':
                    self.btn_build.configure(state='normal', text='สร้าง .mcaddon')
                    messagebox.showerror('สร้างไม่สำเร็จ', payload)
        except queue.Empty:
            pass
        self.win.after(80, self._pump)

    def say(self, s):
        self.status.configure(text=s)

    # ---------------------------------------------------------- ปิด

    def save(self):
        self.cfg['show_backup'] = self.show_backup.get()
        self.cfg['pack_name'] = self.pack_name.get()
        save_cfg(self.cfg)
