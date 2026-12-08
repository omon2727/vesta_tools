import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import os
import shutil

from tooltip import ToolTip

class SearchMoveFeature:
    def __init__(self, app):
        self.app = app
        self.source_folder = tk.StringVar()
        self.article_file = tk.StringVar()
        self.dest_folder_name = tk.StringVar(value="найдено")

    def build_ui(self, parent):
        frame = ttk.LabelFrame(parent, text="Поиск по артикулам и перемещение", padding=15)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Папка с файлами (где искать):").pack(anchor="w")
        row1 = ttk.Frame(frame)
        row1.pack(fill="x", pady=(2, 8))
        ttk.Entry(row1, textvariable=self.source_folder, width=70).pack(side="left", padx=(0, 8))
        ttk.Button(row1, text="Выбрать...", command=self.browse_source).pack(side="left")

        ttk.Label(frame, text="Файл с артикулами (txt, по одному в строке):").pack(anchor="w")
        row2 = ttk.Frame(frame)
        row2.pack(fill="x", pady=(2, 8))
        ttk.Entry(row2, textvariable=self.article_file, width=70).pack(side="left", padx=(0, 8))
        ttk.Button(row2, text="Выбрать...", command=self.browse_articles).pack(side="left")

        ttk.Label(frame, text="Папка назначения (создаётся внутри исходной):").pack(anchor="w", pady=(8, 2))
        ttk.Entry(frame, textvariable=self.dest_folder_name, width=30).pack(anchor="w")

        ttk.Label(frame, text="Ищет файлы, у которых имя (без расширения) совпадает с артикулом,\n"
                              "и перемещает их в папку «найдено». Если файл уже есть — добавляет _1, _2...",
                  foreground="#555", wraplength=700).pack(anchor="w", pady=10)

        btn_row = ttk.Frame(frame)
        btn_row.pack(anchor="w", pady=5)

        btn_run = ttk.Button(btn_row, text="Найти и переместить", command=self.run_search_move)
        btn_run.pack(side="left", padx=(0, 10))
        ToolTip(btn_run, "Ищет файлы по списку артикулов\nи перемещает их в папку назначения")

        ttk.Label(frame, text="Результат:").pack(anchor="w", pady=(15, 4))
        list_frame = ttk.Frame(frame)
        list_frame.pack(fill="both", expand=True)
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        self.log_listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set, font=("Consolas", 9), height=14)
        self.log_listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.log_listbox.yview)

    def browse_source(self):
        path = filedialog.askdirectory(title="Папка с файлами")
        if path:
            self.source_folder.set(path)

    def browse_articles(self):
        path = filedialog.askopenfilename(
            title="Файл с артикулами",
            filetypes=[("Text files", "*.txt"), ("All files", "*.*")]
        )
        if path:
            self.article_file.set(path)

    def run_search_move(self):
        source = self.source_folder.get().strip()
        article_path = self.article_file.get().strip()
        dest_name = self.dest_folder_name.get().strip() or "найдено"

        if not source or not os.path.isdir(source):
            messagebox.showerror("Ошибка", "Укажите существующую папку с файлами!")
            return
        if not article_path or not os.path.isfile(article_path):
            messagebox.showerror("Ошибка", "Укажите файл с артикулами!")
            return

        try:
            with open(article_path, "r", encoding="utf-8") as f:
                articles = {line.strip() for line in f if line.strip()}

            if not articles:
                messagebox.showwarning("Внимание", "Файл артикулов пуст!")
                return

            dest_folder = Path(source) / dest_name
            dest_folder.mkdir(exist_ok=True)

            self.log_listbox.delete(0, tk.END)
            moved = 0
            errors = []

            for root, _, files in os.walk(source):
                if Path(root) == dest_folder or dest_folder in Path(root).parents:
                    continue

                for name in files:
                    base = Path(name).stem
                    if base not in articles:
                        continue

                    src_path = Path(root) / name
                    dest_path = dest_folder / name

                    i = 1
                    while dest_path.exists():
                        dest_path = dest_folder / f"{base}_{i}{Path(name).suffix}"
                        i += 1

                    try:
                        shutil.move(str(src_path), str(dest_path))
                        self.log_listbox.insert(tk.END, f"✓ {name}  →  {dest_path.name}")
                        moved += 1
                    except Exception as e:
                        errors.append(f"{name}: {e}")
                        self.log_listbox.insert(tk.END, f"✗ Ошибка: {name}")

            self.app.status.set(f"Перемещено: {moved}  |  Артикулов в списке: {len(articles)}")

            msg = f"Перемещено файлов: {moved}\nПапка: {dest_folder}"
            if errors:
                msg += f"\n\nОшибок: {len(errors)}"

            messagebox.showinfo("Готово", msg)

        except Exception as e:
            messagebox.showerror("Ошибка", str(e))