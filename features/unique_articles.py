import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import os
import re
import sys

from tooltip import ToolTip

class UniqueArticlesFeature:
    def __init__(self, app):
        self.app = app
        self.folder_path = tk.StringVar()
        self.unique_articles = []
        self.ctrl_key_binding_id = None

    def build_ui(self, parent):
        frame = ttk.LabelFrame(parent, text="Уникальные артикулы из папки", padding=15)
        frame.pack(fill="both", expand=True)

        row = ttk.Frame(frame)
        row.pack(fill="x", pady=(0, 8))
        ttk.Entry(row, textvariable=self.folder_path, width=70).pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Выбрать папку...", command=self.browse_folder).pack(side="left")

        ttk.Label(frame, text="Скрипт берёт имена файлов, убирает суффиксы _1, _2, _3... и оставляет только уникальные значения.",
                  foreground="#555", wraplength=700).pack(anchor="w", pady=(0, 10))

        btn_row = ttk.Frame(frame)
        btn_row.pack(anchor="w", pady=5)

        btn_find = ttk.Button(btn_row, text="Найти уникальные артикулы", command=self.find_unique_articles)
        btn_find.pack(side="left", padx=(0, 10))
        ToolTip(btn_find, "Сканирует выбранную папку и собирает\nуникальные артикулы из имён файлов")

        btn_save = ttk.Button(btn_row, text="Сохранить на рабочий стол", command=self.save_unique_to_desktop)
        btn_save.pack(side="left", padx=(0, 10))
        ToolTip(btn_save, "Сохраняет список артикулов в файл\nUnique_Articles.txt на рабочем столе")

        btn_copy = ttk.Button(btn_row, text="Скопировать в буфер обмена", command=self.copy_unique_to_clipboard)
        btn_copy.pack(side="left")
        ToolTip(btn_copy, "Копирует весь список артикулов\nв буфер обмена")

        ttk.Label(frame, text="Найденные артикулы:").pack(anchor="w", pady=(15, 4))

        list_frame = ttk.Frame(frame)
        list_frame.pack(fill="both", expand=True)
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        self.unique_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set, font=("Consolas", 10), height=18)
        self.unique_listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.unique_listbox.yview)
        if self.ctrl_key_binding_id is None:
            self.ctrl_key_binding_id = self.app.root.bind("<Control-KeyPress>", self.on_ctrl_key, add="+")

    def on_ctrl_key(self, event):
        if sys.platform.startswith("win"):
            c_keycode = 67
        elif sys.platform == "darwin":
            c_keycode = 8
        else:
            c_keycode = 54

        modifier_mask = 0x8 if sys.platform == "darwin" else 0x4
        keysym = (event.keysym or "").lower()
        char = (getattr(event, "char", "") or "").lower()
        is_copy_key = (
            event.keycode == c_keycode
            or keysym in ("c", "cyrillic_es")
            or char in ("c", "с", "\x03")
        )
        if not event.state & modifier_mask or not is_copy_key:
            return

        try:
            if not self.unique_listbox.winfo_exists():
                return
            focus = self.app.root.focus_get()
            under_pointer = self.app.root.winfo_containing(event.x_root, event.y_root)
        except (KeyError, tk.TclError):
            return

        if focus is not self.unique_listbox and under_pointer is not self.unique_listbox:
            return

        selection = self.unique_listbox.curselection()
        if not selection:
            return "break"

        self.app.root.clipboard_clear()
        self.app.root.clipboard_append(self.unique_listbox.get(selection[0]))
        self.app.root.update_idletasks()
        self.app.status.set("Артикул скопирован")
        return "break"

    def browse_folder(self):
        path = filedialog.askdirectory(title="Выберите папку с файлами")
        if path:
            self.folder_path.set(path)
            self.app.status.set(f"Выбрана папка: {path}")

    def find_unique_articles(self):
        folder = self.folder_path.get()
        if not folder or not os.path.isdir(folder):
            messagebox.showerror("Ошибка", "Сначала выберите существующую папку!")
            return
        try:
            articles = set()
            total_files = 0
            for root, _, files in os.walk(folder):
                for name in files:
                    total_files += 1
                    base = Path(name).stem
                    cleaned = re.sub(r'_\d+$', '', base).strip()
                    if cleaned:
                        articles.add(cleaned)

            self.unique_articles = sorted(articles)
            self.unique_listbox.delete(0, tk.END)
            for art in self.unique_articles:
                self.unique_listbox.insert(tk.END, art)

            self.app.status.set(f"Файлов: {total_files}  |  Уникальных артикулов: {len(self.unique_articles)}")
            messagebox.showinfo("Готово", f"Всего файлов: {total_files}\nУникальных артикулов: {len(self.unique_articles)}")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def save_unique_to_desktop(self):
        if not self.unique_articles:
            messagebox.showwarning("Внимание", "Сначала выполните поиск артикулов!")
            return
        try:
            desktop = Path.home() / "Desktop"
            if not desktop.exists():
                desktop = Path.home() / "Рабочий стол"
            out = desktop / "Unique_Articles.txt"
            with open(out, "w", encoding="utf-8") as f:
                for art in self.unique_articles:
                    f.write(art + "\n")
            self.app.status.set(f"Сохранено: {out}")
            messagebox.showinfo("Успех", f"Файл сохранён на рабочий стол:\n{out}")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def copy_unique_to_clipboard(self):
        if not self.unique_articles:
            messagebox.showwarning("Внимание", "Сначала выполните поиск артикулов!")
            return
        try:
            text = "\n".join(self.unique_articles)
            self.app.root.clipboard_clear()
            self.app.root.clipboard_append(text)
            self.app.root.update()
            self.app.status.set(f"Скопировано в буфер: {len(self.unique_articles)} артикулов")
            messagebox.showinfo("Готово", f"Скопировано {len(self.unique_articles)} артикулов в буфер обмена")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))