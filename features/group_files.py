import os
import shutil
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


class GroupFilesFeature:
    def __init__(self, app):
        self.app = app
        self.source_folder = tk.StringVar()
        self.files_per_folder = tk.StringVar(value="10000")

    def build_ui(self, parent):
        frame = ttk.LabelFrame(parent, text="Группировка файлов по папкам", padding=15)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Исходная папка (поиск файлов выполняется рекурсивно):").pack(anchor="w")
        source_row = ttk.Frame(frame)
        source_row.pack(fill="x", pady=(2, 10))
        ttk.Entry(source_row, textvariable=self.source_folder, width=70).pack(side="left", padx=(0, 8))
        ttk.Button(source_row, text="Выбрать...", command=self.browse_source).pack(side="left")

        count_row = ttk.Frame(frame)
        count_row.pack(anchor="w", pady=(0, 8))
        ttk.Label(count_row, text="Файлов в одной папке:").pack(side="left", padx=(0, 8))
        ttk.Entry(count_row, textvariable=self.files_per_folder, width=12).pack(side="left")

        ttk.Label(
            frame,
            text=(
                "Файлы сортируются по имени и перемещаются в подпапки 1, 2, 3... "
                "Существующие папки с числовыми именами пропускаются при поиске и не перезаписываются. "
                "Файлы вида имя_3 и имя_4 считаются одной серией. "
                "При совпадении имён файлов добавляется суффикс."
            ),
            foreground="#555",
            wraplength=760
        ).pack(anchor="w", pady=(0, 10))

        ttk.Button(frame, text="Распределить файлы", command=self.group_files).pack(anchor="w", pady=(0, 12))

        ttk.Label(frame, text="Результат:").pack(anchor="w", pady=(0, 4))
        log_frame = ttk.Frame(frame)
        log_frame.pack(fill="both", expand=True)
        scrollbar = ttk.Scrollbar(log_frame)
        scrollbar.pack(side="right", fill="y")
        self.log_listbox = tk.Listbox(log_frame, yscrollcommand=scrollbar.set, height=14)
        self.log_listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.log_listbox.yview)

    def browse_source(self):
        path = filedialog.askdirectory(title="Выберите исходную папку")
        if path:
            self.source_folder.set(path)

    def group_files(self):
        source_text = self.source_folder.get().strip()
        if not source_text:
            messagebox.showerror("Ошибка", "Выберите исходную папку.")
            return

        source = Path(source_text)
        if not source.is_dir():
            messagebox.showerror("Ошибка", "Укажите существующую исходную папку.")
            return

        try:
            files_per_folder = int(self.files_per_folder.get().strip())
            if files_per_folder <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Количество файлов в папке должно быть положительным целым числом.")
            return

        existing_output_dirs = {
            child.name for child in source.iterdir()
            if child.is_dir() and child.name.isdecimal()
        }
        files = []
        for root, dirs, names in os.walk(source):
            if Path(root) == source:
                dirs[:] = [name for name in dirs if name not in existing_output_dirs]
            files.extend(Path(root) / name for name in names)
        files.sort(key=lambda path: (path.name.casefold(), str(path).casefold()))
        file_groups = self._group_files(files)

        if not files:
            messagebox.showwarning("Внимание", "Файлы для распределения не найдены.")
            return

        if not messagebox.askyesno(
            "Подтверждение",
            f"Найдено файлов: {len(files)}\n"
            f"Лимит — {files_per_folder} файлов; серии не разделяются, даже если серия больше лимита.\n\n"
            f"Файлы будут перемещены в числовые подпапки внутри:\n{source}\n\nПродолжить?"
        ):
            return

        self.log_listbox.delete(0, tk.END)
        self.log_listbox.insert(tk.END, f"Найдено файлов: {len(files)}")
        self.log_listbox.insert(tk.END, "Начинаю распределение...")

        folder_number = 1
        current_count = 0
        moved = 0
        used_folders = set()
        errors = []

        for file_group in file_groups:
            if current_count and current_count + len(file_group) > files_per_folder:
                self.log_listbox.insert(tk.END, f"Папка {folder_number} заполнена ({current_count} файлов)")
                folder_number += 1
                current_count = 0

            if current_count == 0:
                while str(folder_number) in existing_output_dirs:
                    folder_number += 1
                dest_folder = source / str(folder_number)
                try:
                    dest_folder.mkdir(exist_ok=True)
                    used_folders.add(folder_number)
                    self.log_listbox.insert(tk.END, f"Папка {folder_number}")
                except OSError as error:
                    errors.append(f"Не удалось создать папку {dest_folder}: {error}")
                    self.log_listbox.insert(tk.END, f"Ошибка создания папки {folder_number}")
                    break

            for file_path in file_group:
                dest_path = self._unique_destination(dest_folder, file_path.name)
                try:
                    shutil.move(str(file_path), str(dest_path))
                    current_count += 1
                    moved += 1
                except OSError as error:
                    errors.append(f"{file_path}: {error}")

                if moved and moved % 100 == 0:
                    self.app.root.update_idletasks()

            if current_count >= files_per_folder:
                self.log_listbox.insert(tk.END, f"Папка {folder_number} заполнена ({current_count} файлов)")
                folder_number += 1
                current_count = 0

        if current_count:
            self.log_listbox.insert(tk.END, f"Папка {folder_number} заполнена ({current_count} файлов)")

        self.log_listbox.insert(tk.END, "=== ГОТОВО ===")
        self.log_listbox.insert(tk.END, f"Перемещено файлов: {moved} из {len(files)}")
        self.log_listbox.insert(tk.END, f"Использовано папок: {len(used_folders)}")
        if errors:
            self.log_listbox.insert(tk.END, f"Ошибок: {len(errors)} (подробности в сообщении)")
            messagebox.showwarning(
                "Готово с ошибками",
                f"Перемещено файлов: {moved} из {len(files)}\n"
                f"Использовано папок: {len(used_folders)}\nОшибок: {len(errors)}\n\n"
                + "\n".join(errors[:10])
            )
        else:
            messagebox.showinfo(
                "Готово",
                f"Всего файлов: {len(files)}\nПеремещено файлов: {moved}\n"
                f"Создано/использовано папок: {len(used_folders)}\nПапка: {source}"
            )

        self.app.status.set(f"Перемещено файлов: {moved} из {len(files)}")

    @staticmethod
    def _group_files(files):
        groups = {}
        for file_path in files:
            stem_parts = file_path.stem.rsplit("_", 1)
            if len(stem_parts) == 2 and stem_parts[1].isdecimal():
                base_name = stem_parts[0]
            else:
                base_name = file_path.stem

            key = (base_name.casefold(), file_path.suffix.casefold())
            groups.setdefault(key, []).append(file_path)

        file_groups = list(groups.values())
        for group in file_groups:
            group.sort(key=lambda path: (path.name.casefold(), str(path).casefold()))
        file_groups.sort(key=lambda group: (group[0].name.casefold(), str(group[0]).casefold()))
        return file_groups

    @staticmethod
    def _unique_destination(folder, filename):
        destination = folder / filename
        if not destination.exists():
            return destination

        original = Path(filename)
        index = 1
        while True:
            destination = folder / f"{original.stem}_{index}{original.suffix}"
            if not destination.exists():
                return destination
            index += 1
