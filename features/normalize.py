import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import os
import re
import sys

from tooltip import ToolTip

class NormalizeFeature:
    def __init__(self, app):
        self.app = app
        self.folder = tk.StringVar()
        self.pending_renames = []
        self.rename_log = []
        self.rules = []
        self.preserve_match_for_long_suffix = tk.BooleanVar(value=True)
        self.show_only_long_suffix_matches = tk.BooleanVar(value=False)
        self.ctrl_key_binding_id = None

    def build_ui(self, parent):
        # The feature instance survives navigation, but its widgets do not.
        self.listbox = None
        frame = ttk.LabelFrame(parent, text="Нормализация названий файлов", padding=15)
        frame.pack(fill="both", expand=True)

        row = ttk.Frame(frame)
        row.pack(fill="x", pady=(0, 8))
        ttk.Entry(row, textvariable=self.folder, width=70).pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Выбрать папку...", command=self.browse_folder).pack(side="left")

        ttk.Label(frame, text="Убирает из имён файлов пробелы, дефисы (-) и точки (.).\n"
                              "Пример: \"ABC-123.45 file.jpg\" → \"ABC12345file.jpg\"",
                  foreground="#555", wraplength=700).pack(anchor="w", pady=(0, 10))

        rules_frame = ttk.LabelFrame(frame, text="Дополнительные замены в имени файла", padding=8)
        rules_frame.pack(fill="x", pady=(0, 8))
        ttk.Checkbutton(
            rules_frame,
            text="Не применять замену, если после совпадения больше 2 символов",
            variable=self.preserve_match_for_long_suffix,
        ).pack(anchor="w", pady=(0, 4))
        ttk.Checkbutton(
            rules_frame,
            text="Показывать только результаты, где после совпадения больше 2 символов",
            variable=self.show_only_long_suffix_matches,
        ).pack(anchor="w", pady=(0, 4))
        rules_header = ttk.Frame(rules_frame)
        rules_header.pack(fill="x", pady=(0, 4))
        ttk.Label(rules_header, text="Заменить символ или текст на указанный вариант (при пересечении применяется самое длинное правило).",
                  foreground="#555").pack(side="left", fill="x", expand=True)
        ttk.Button(rules_header, text="+", width=3, command=self.add_rule).pack(side="right")
        self.rules_rows = ttk.Frame(rules_frame)
        self.rules_rows.pack(fill="x")
        if self.rules:
            self.rules = [
                self.create_rule_row(source, replacement)
                for source, replacement, _ in self.rules
            ]
        else:
            self.add_rule()

        btn_row = ttk.Frame(frame)
        btn_row.pack(anchor="w", pady=5)

        btn_preview = ttk.Button(btn_row, text="Предпросмотр изменений", command=self.preview_normalize)
        btn_preview.pack(side="left", padx=(0, 10))
        ToolTip(btn_preview, "Показывает, какие файлы будут переименованы\nи как будут выглядеть новые имена")

        btn_apply = ttk.Button(btn_row, text="Применить нормализацию", command=self.apply_normalize)
        btn_apply.pack(side="left", padx=(0, 10))
        ToolTip(btn_apply, "Выполняет переименование файлов\nсогласно предпросмотру")

        btn_undo = ttk.Button(btn_row, text="Откатить последние изменения", command=self.undo_normalize)
        btn_undo.pack(side="left")
        ToolTip(btn_undo, "Возвращает файлы к предыдущим именам\n(работает только для последнего применения)")

        ttk.Label(frame, text="Список изменений (старое → новое):").pack(anchor="w", pady=(15, 4))

        list_frame = ttk.Frame(frame)
        list_frame.pack(fill="both", expand=True)
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        self.listbox = tk.Listbox(list_frame, yscrollcommand=scrollbar.set, font=("Consolas", 9), height=16)
        self.listbox.pack(side="left", fill="both", expand=True)
        scrollbar.config(command=self.listbox.yview)
        if self.ctrl_key_binding_id is None:
            self.ctrl_key_binding_id = self.app.root.bind("<Control-KeyPress>", self.on_ctrl_key, add="+")

    def on_ctrl_key(self, event):
        c_keycode = 67 if sys.platform.startswith("win") else 8 if sys.platform == "darwin" else 54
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
            if not self.listbox.winfo_exists():
                return
            focus = self.app.root.focus_get()
            under_pointer = self.app.root.winfo_containing(event.x_root, event.y_root)
        except (KeyError, tk.TclError):
            return

        if focus is not self.listbox and under_pointer is not self.listbox:
            return

        selection = self.listbox.curselection()
        if not selection:
            return "break"

        self.app.root.clipboard_clear()
        self.app.root.clipboard_append(self.listbox.get(selection[0]))
        self.app.root.update_idletasks()
        self.app.status.set("Строка предпросмотра скопирована")
        return "break"

    def browse_folder(self):
        path = filedialog.askdirectory(title="Выберите папку для нормализации имён")
        if path:
            self.folder.set(path)
            self.app.status.set(f"Папка для нормализации: {path}")

    def add_rule(self):
        source = tk.StringVar()
        replacement = tk.StringVar()
        rule = self.create_rule_row(source, replacement)
        self.rules.append(rule)

        source.trace_add("write", self.rules_changed)
        replacement.trace_add("write", self.rules_changed)
        self.rules_changed()

    def create_rule_row(self, source, replacement):
        row = ttk.Frame(self.rules_rows)
        row.pack(fill="x", pady=2)
        rule = (source, replacement, row)

        ttk.Label(row, text="Заменить:").pack(side="left", padx=(0, 4))
        ttk.Entry(row, textvariable=source, width=18).pack(side="left", padx=(0, 6))
        ttk.Label(row, text="на").pack(side="left", padx=(0, 6))
        ttk.Entry(row, textvariable=replacement, width=18).pack(side="left", padx=(0, 6))
        ttk.Button(row, text="−", width=3, command=lambda: self.remove_rule(rule)).pack(side="left")
        return rule

    def remove_rule(self, rule):
        self.rules.remove(rule)
        rule[2].destroy()
        self.rules_changed()

    def rules_changed(self, *_):
        self.pending_renames = []
        listbox = getattr(self, "listbox", None)
        if listbox is not None:
            try:
                if listbox.winfo_exists():
                    listbox.delete(0, tk.END)
            except tk.TclError:
                # Navigation can destroy the old listbox before its traces fire.
                self.listbox = None

    def get_rules(self):
        rules = []
        for source, replacement, _ in self.rules:
            source_text = source.get()
            replacement_text = replacement.get()
            if not source_text and not replacement_text:
                continue
            if not source_text:
                raise ValueError("В правиле укажите текст, который нужно заменить.")
            rules.append((source_text, replacement_text))
        return rules

    def preview_normalize(self):
        folder = self.folder.get()
        if not folder or not os.path.isdir(folder):
            messagebox.showerror("Ошибка", "Сначала выберите существующую папку!")
            return
        try:
            self.pending_renames = []
            self.listbox.delete(0, tk.END)
            rules = self.get_rules()

            for root, _, files in os.walk(folder):
                for name in files:
                    old_path = Path(root) / name
                    stem = old_path.stem
                    ext = old_path.suffix
                    if (
                        self.show_only_long_suffix_matches.get()
                        and not self.has_long_suffix_match(stem, rules)
                    ):
                        continue
                    new_stem = self.normalize_stem(
                        stem,
                        rules,
                        self.preserve_match_for_long_suffix.get(),
                    )
                    new_name = new_stem + ext
                    if name != new_name:
                        new_path = old_path.with_name(new_name)
                        self.pending_renames.append((old_path, new_path))
                        self.listbox.insert(tk.END, f"{name}  →  {new_name}")

            count = len(self.pending_renames)
            self.app.status.set(f"Найдено файлов для переименования: {count}")
            if count == 0:
                messagebox.showinfo("Результат", "Нет файлов, требующих нормализации.")
            else:
                messagebox.showinfo("Предпросмотр", f"Найдено {count} файлов для переименования.\n"
                                                    "Проверьте список и нажмите «Применить нормализацию».")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    @staticmethod
    def has_long_suffix_match(stem, rules):
        normalized = re.sub(r'[\s\-\.]+', '', stem)
        replacements = {}
        for source, replacement in sorted(rules, key=lambda rule: len(rule[0]), reverse=True):
            replacements.setdefault(source, replacement)
        sources = sorted(replacements, key=len, reverse=True)

        index = 0
        while index < len(normalized):
            source = next((candidate for candidate in sources if normalized.startswith(candidate, index)), None)
            if source is None:
                index += 1
                continue
            if len(normalized) - index - len(source) > 2:
                return True
            index += len(source)
        return False

    @staticmethod
    def normalize_stem(stem, rules, preserve_match_for_long_suffix=True):
        normalized = re.sub(r'[\s\-\.]+', '', stem)
        replacements = {}
        for source, replacement in sorted(rules, key=lambda rule: len(rule[0]), reverse=True):
            replacements.setdefault(source, replacement)
        if not replacements:
            return normalized

        sources = sorted(replacements, key=len, reverse=True)
        result = []
        index = 0
        applied_sources = set()
        underscore_run_start = -1
        underscore_pair_replacements = 0
        while index < len(normalized):
            if normalized[index] == "_":
                if index == 0 or normalized[index - 1] != "_":
                    underscore_run_start = index
                    underscore_pair_replacements = 0
                run_end = index
                while run_end < len(normalized) and normalized[run_end] == "_":
                    run_end += 1
                odd_underscore_run = (run_end - underscore_run_start) % 2 == 1
            else:
                odd_underscore_run = False

            source = next((candidate for candidate in sources if normalized.startswith(candidate, index)), None)
            if source is None:
                result.append(normalized[index])
                index += 1
                continue

            if source in applied_sources:
                result.append(source)
                index += len(source)
                continue

            if (
                preserve_match_for_long_suffix
                and len(normalized) - index - len(source) > 2
            ):
                result.append(source)
                index += len(source)
                continue

            if (
                source == "__"
                and odd_underscore_run
                and underscore_pair_replacements
            ):
                # In an odd-length underscore run, do not consume a second pair
                # (for example, _____ must not become -- plus an underscore).
                result.append(source)
            else:
                result.append(replacements[source])
                applied_sources.add(source)
                if source == "__":
                    underscore_pair_replacements += 1
            index += len(source)

        return "".join(result)

    def apply_normalize(self):
        if not self.pending_renames:
            messagebox.showwarning("Внимание", "Сначала выполните предпросмотр изменений!")
            return
        try:
            success = 0
            errors = []
            self.rename_log = []

            for old_path, new_path in self.pending_renames:
                try:
                    if new_path.exists():
                        errors.append(f"Уже существует: {new_path.name}")
                        continue
                    old_path.rename(new_path)
                    self.rename_log.append((str(new_path), str(old_path)))
                    success += 1
                except Exception as e:
                    errors.append(f"{old_path.name}: {e}")

            self.pending_renames = []
            self.listbox.delete(0, tk.END)

            msg = f"Успешно переименовано: {success}"
            if errors:
                msg += f"\n\nОшибки ({len(errors)}):\n" + "\n".join(errors[:10])
                if len(errors) > 10:
                    msg += "\n..."
            self.app.status.set(f"Переименовано: {success}")
            messagebox.showinfo("Результат", msg)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def undo_normalize(self):
        if not self.rename_log:
            messagebox.showwarning("Внимание", "Нет операций для отката!")
            return
        try:
            success = 0
            errors = []
            for current_path, original_path in reversed(self.rename_log):
                try:
                    current = Path(current_path)
                    original = Path(original_path)
                    if current.exists():
                        if original.exists():
                            errors.append(f"Нельзя откатить, файл уже существует: {original.name}")
                            continue
                        current.rename(original)
                        success += 1
                except Exception as e:
                    errors.append(f"{current_path}: {e}")

            self.rename_log = []
            self.app.status.set(f"Откат выполнен: {success} файлов")
            msg = f"Успешно откатили: {success}"
            if errors:
                msg += f"\n\nОшибки ({len(errors)}):\n" + "\n".join(errors[:10])
            messagebox.showinfo("Откат", msg)
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))