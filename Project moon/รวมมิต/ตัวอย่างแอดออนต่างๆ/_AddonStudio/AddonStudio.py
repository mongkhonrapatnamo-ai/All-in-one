# -*- coding: utf-8 -*-
"""Addon Studio - ห้องทำงานแอดออน Bedrock

สองแท็บ
  ปั้นแอดออนใหม่  โยนไฟล์โมเดล/เท็กซ์เจอร์เข้ามา แล้วมันจัดโครงสร้างให้ครบ
                  ทั้ง manifest / item / attachable / item_texture / .mcaddon
  รวมแอดออน       สแกนคลังทั้งหมด เลือกที่อยากใช้ แล้วรวมเป็นชุดเดียว
                  แก้ UUID ที่ชนกันและ manifest ที่ผิดให้ระหว่างทาง

เปิดโปรแกรม: ดับเบิลคลิก START.vbs  (หรือ python AddonStudio.py)
ไฟล์ต้นฉบับของคุณไม่ถูกแก้เลย ทุกอย่างเขียนลงโฟลเดอร์ "ผลลัพธ์"
"""
import os
import sys
import traceback

import tkinter as tk
from tkinter import messagebox, ttk

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'tools'))

from manager_tab import (BG, CARD, FG, DIM, LINE, ACCENT, SEL,     # noqa: E402
                         FONT_B, ManagerTab)
from forge_tab import ForgeTab                                     # noqa: E402


def make_root():
    """ใช้ TkinterDnD ถ้ามี เพื่อให้ลากไฟล์มาวางได้"""
    try:
        from tkinterdnd2 import TkinterDnD
        return TkinterDnD.Tk(), True
    except Exception:
        return tk.Tk(), False


def main():
    root, dnd = make_root()
    root.title('Addon Studio')
    root.geometry('1240x820')
    root.minsize(1040, 660)
    root.configure(bg=BG)

    style = ttk.Style()
    try:
        style.theme_use('clam')
    except Exception:
        pass
    style.configure('TNotebook', background=BG, borderwidth=0, tabmargins=[14, 10, 0, 0])
    style.configure('TNotebook.Tab', background=CARD, foreground=DIM,
                    padding=[22, 9], borderwidth=0, font=FONT_B)
    style.map('TNotebook.Tab',
              background=[('selected', BG)], foreground=[('selected', ACCENT)])
    style.configure('TFrame', background=BG)
    # สไตล์ของ combobox ต้องตั้งก่อนสร้างแท็บ ไม่งั้นอันในแท็บแรกจะอ่านไม่ออก
    style.configure('D.TCombobox', fieldbackground=CARD, background=CARD,
                    foreground=FG, arrowcolor=FG, bordercolor=LINE,
                    lightcolor=CARD, darkcolor=CARD, selectbackground=CARD,
                    selectforeground=FG, padding=4)
    style.map('D.TCombobox', fieldbackground=[('readonly', CARD)],
              foreground=[('readonly', FG)],
              selectbackground=[('readonly', CARD)],
              selectforeground=[('readonly', FG)])
    root.option_add('*TCombobox*Listbox.background', CARD)
    root.option_add('*TCombobox*Listbox.foreground', FG)
    root.option_add('*TCombobox*Listbox.selectBackground', SEL)
    root.option_add('*TCombobox*Listbox.selectForeground', FG)

    nb = ttk.Notebook(root)
    nb.pack(fill='both', expand=True)

    f1 = tk.Frame(nb, bg=BG)
    f2 = tk.Frame(nb, bg=BG)
    nb.add(f1, text='  ปั้นแอดออนใหม่  ')
    nb.add(f2, text='  รวมแอดออน  ')

    forge_tab = ForgeTab(f1, root)
    manager = ManagerTab(f2, root)

    def on_tab(_e=None):
        if nb.index(nb.select()) == 1:
            manager.ensure_loaded()
    nb.bind('<<NotebookTabChanged>>', on_tab)

    if not dnd:
        tk.Label(root, text='ลากไฟล์มาวางไม่ได้ (ไม่มีโมดูล tkinterdnd2) '
                            '- ใช้ปุ่ม "เลือกไฟล์..." แทนได้',
                 bg=BG, fg=DIM).pack(fill='x', padx=14, pady=(0, 6))

    def on_close():
        try:
            forge_tab.save()
            manager.save()
        except Exception:
            pass
        root.destroy()

    root.protocol('WM_DELETE_WINDOW', on_close)
    root.mainloop()


if __name__ == '__main__':
    try:
        main()
    except Exception:
        try:
            messagebox.showerror('เปิดโปรแกรมไม่สำเร็จ', traceback.format_exc())
        except Exception:
            sys.stderr.write(traceback.format_exc())
