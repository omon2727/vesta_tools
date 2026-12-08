import os
import numbers
import sys
import unicodedata
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import pandas as pd

from features.excel_columns import find_column, read_excel_columns


class ArticleLookupFeature:
    def __init__(self, app):
        self.app = app
        self.input_file = tk.StringVar()
        self.search_column = tk.StringVar()
        self.lookup_column = tk.StringVar()
        self.normalize_articles = tk.BooleanVar(value=True)
        self.result_df = None
        self.preview_rows = []
        self.preview_headers = []
        self.preview_column_ids = []
        self.visible_preview_column_ids = []
        self.column_widths = {}
        self.match_column_visible = False
        self.match_column_index = None
        self.preview_cell = None
        self.cell_tooltip_window = None
        self.tooltip_cell = None
        self.export_window = None
        self.ctrl_key_binding_id = None

    def build_ui(self, parent):
        frame = ttk.LabelFrame(parent, text="Поиск соответствий артикулов", padding=12)
        frame.pack(fill="both", expand=True)

        file_row = ttk.Frame(frame)
        file_row.pack(fill="x")
        ttk.Entry(file_row, textvariable=self.input_file, width=70).pack(side="left", padx=(0, 8))
        ttk.Button(file_row, text="Выбрать Excel...", command=self.browse_file).pack(side="left")

        ttk.Label(
            frame,
            text="Выберите столбцы из этой книги для поиска соответствий артикулов.",
            foreground="#555",
            wraplength=760
        ).pack(anchor="w", pady=(8, 10))

        columns_frame = ttk.Frame(frame)
        columns_frame.pack(fill="x")
        ttk.Label(columns_frame, text="Артикулы для поиска:").grid(row=0, column=0, sticky="w", padx=(0, 12))
        ttk.Label(columns_frame, text="Артикулы для сопоставления:").grid(row=0, column=1, sticky="w")
        self.search_combo = ttk.Combobox(
            columns_frame, textvariable=self.search_column, state="readonly", width=36
        )
        self.search_combo.grid(row=1, column=0, sticky="ew", padx=(0, 12), pady=(3, 10))
        self.lookup_combo = ttk.Combobox(
            columns_frame, textvariable=self.lookup_column, state="readonly", width=36
        )
        self.lookup_combo.grid(row=1, column=1, sticky="ew", pady=(3, 10))
        columns_frame.columnconfigure(0, weight=1)
        columns_frame.columnconfigure(1, weight=1)

        ttk.Checkbutton(
            columns_frame,
            text="Нормализовать артикулы перед сопоставлением",
            variable=self.normalize_articles,
            command=self.clear_result
        ).grid(row=2, column=0, columnspan=2, sticky="w", pady=(0, 2))
        ttk.Label(
            columns_frame,
            text="В нижний регистр; удаляются пробельные символы и варианты разделителей: дефисы, _, ., / и \\.",
            foreground="#555"
        ).grid(row=3, column=0, columnspan=2, sticky="w", pady=(0, 8))

        ttk.Label(frame, text="Столбцы с информацией, которую нужно добавить:").pack(anchor="w")
        info_choice_row = ttk.Frame(frame)
        info_choice_row.pack(fill="x", pady=(3, 4))
        self.info_column_choice = tk.StringVar()
        self.info_column_combo = ttk.Combobox(
            info_choice_row, textvariable=self.info_column_choice, state="readonly", width=45
        )
        self.info_column_combo.pack(side="left", fill="x", expand=True, padx=(0, 6))
        ttk.Button(info_choice_row, text="+", width=3, command=self.add_info_column).pack(side="left")
        ttk.Button(info_choice_row, text="−", width=3, command=self.remove_info_column).pack(side="left", padx=(4, 0))

        ttk.Label(frame, text="Выбранные столбцы:").pack(anchor="w")
        info_frame = ttk.Frame(frame)
        info_frame.pack(fill="x", pady=(3, 10))
        info_scrollbar = ttk.Scrollbar(info_frame)
        info_scrollbar.pack(side="right", fill="y")
        self.info_listbox = tk.Listbox(
            info_frame, selectmode=tk.SINGLE, height=4,
            yscrollcommand=info_scrollbar.set, exportselection=False
        )
        self.info_listbox.pack(side="left", fill="x", expand=True)
        info_scrollbar.config(command=self.info_listbox.yview)

        action_row = ttk.Frame(frame)
        action_row.pack(fill="x", pady=(0, 6))
        ttk.Button(action_row, text="Предпросмотр", command=self.preview_matches).pack(side="left", padx=(0, 8))
        self.save_button = ttk.Button(
            action_row, text="Формирование конечного файла", command=self.open_export_window, state="disabled"
        )
        self.save_button.pack(side="left")
        self.toggle_match_button = ttk.Button(
            action_row, text="Показать найденные артикулы", command=self.toggle_match_articles
        )
        self.toggle_match_button.pack(side="left", padx=(8, 0))
        self.summary = tk.StringVar()
        ttk.Label(action_row, textvariable=self.summary, foreground="#1a5fb4").pack(side="left", padx=12)

        preview_frame = ttk.Frame(frame)
        preview_frame.pack(fill="both", expand=True)
        self.preview_tree = ttk.Treeview(preview_frame, show="headings")
        vertical_scrollbar = ttk.Scrollbar(preview_frame, orient="vertical", command=self.preview_tree.yview)
        horizontal_scrollbar = ttk.Scrollbar(preview_frame, orient="horizontal", command=self.preview_tree.xview)
        self.preview_tree.configure(
            yscrollcommand=vertical_scrollbar.set,
            xscrollcommand=horizontal_scrollbar.set
        )
        self.preview_tree.grid(row=0, column=0, sticky="nsew")
        vertical_scrollbar.grid(row=0, column=1, sticky="ns")
        horizontal_scrollbar.grid(row=1, column=0, sticky="ew")
        preview_frame.rowconfigure(0, weight=1)
        preview_frame.columnconfigure(0, weight=1)

        self.search_combo.bind("<<ComboboxSelected>>", self.clear_result)
        self.lookup_combo.bind("<<ComboboxSelected>>", self.clear_result)
        self.info_listbox.bind("<<ListboxSelect>>", self.clear_result)
        self.preview_tree.bind("<Button-1>", self.set_preview_cell, add="+")
        self.preview_tree.bind("<ButtonRelease-1>", self.remember_column_widths)
        if self.ctrl_key_binding_id is None:
            self.ctrl_key_binding_id = self.app.root.bind("<Control-KeyPress>", self.on_ctrl_key, add="+")
        # Handle Ctrl+C before ttk.Treeview's class-level KeyPress binding can
        # consume the event; keep the root binding for other widgets.
        self.preview_tree.bind("<Control-KeyPress>", self.on_ctrl_key, add="+")
        self.preview_tree.bind("<Control-Insert>", self.copy_selected_cell)
        self.preview_menu = tk.Menu(self.preview_tree, tearoff=0)
        self.preview_menu.add_command(label="Копировать", command=self.copy_selected_cell)

        def show_preview_menu(event):
            self.set_preview_cell(event)
            self.preview_menu.tk_popup(event.x_root, event.y_root)

        self.preview_tree.bind("<Button-3>", show_preview_menu)
        self.preview_tree.bind("<Motion>", self.show_cell_tooltip)
        self.preview_tree.bind("<Leave>", self.hide_cell_tooltip)

    def browse_file(self):
        path = filedialog.askopenfilename(
            title="Выберите Excel-файл",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")]
        )
        if not path:
            return
        try:
            columns = read_excel_columns(path)
            self.input_file.set(path)
            self.search_combo["values"] = columns
            self.lookup_combo["values"] = columns
            self.info_column_combo["values"] = columns
            self.search_column.set("")
            self.lookup_column.set("")
            self.info_column_choice.set("")
            self.info_listbox.delete(0, tk.END)
            self.clear_result()
            self.app.status.set(f"Выбран файл: {Path(path).name}  |  столбцов: {len(columns)}")
        except Exception as e:
            messagebox.showerror("Ошибка", f"Не удалось прочитать столбцы Excel:\n{e}")

    def add_info_column(self):
        column = self.info_column_choice.get()
        if not column:
            return
        existing = [self.info_listbox.get(index) for index in range(self.info_listbox.size())]
        if column in existing:
            self.app.status.set(f"Столбец уже добавлен: {column}")
            return
        self.info_listbox.insert(tk.END, column)
        self.info_column_choice.set("")
        self.clear_result()

    def remove_info_column(self):
        selection = self.info_listbox.curselection()
        if not selection:
            return
        self.info_listbox.delete(selection[0])
        self.clear_result()

    @staticmethod
    def normalize_article(value, normalize=True):
        if pd.isna(value):
            return ""
        if not normalize:
            return str(value)
        if isinstance(value, numbers.Real) and float(value).is_integer():
            value = str(int(value))
        separators = {
            ".", "/", "\\", "\u2212", "\u2044", "\u2215", "\u29f8",
            "\uff0e", "\uff0f", "\uff3c", "\uff3f", "\u2024", "\u2025", "\u2026"
        }
        normalized = []
        for character in str(value).lower():
            category = unicodedata.category(character)
            if character.isspace() or category in ("Pd", "Pc", "Cf") or character in separators:
                continue
            normalized.append(character)
        return "".join(normalized)

    @staticmethod
    def display_value(value):
        if pd.isna(value):
            return ""
        if isinstance(value, numbers.Real) and not isinstance(value, bool) and float(value).is_integer():
            return str(int(value))
        return str(value)

    def clear_result(self, _event=None):
        self.result_df = None
        self.preview_rows = []
        self.preview_headers = []
        self.preview_column_ids = []
        self.visible_preview_column_ids = []
        self.preview_cell = None
        self.match_column_visible = False
        self.match_column_index = None
        self.summary.set("")
        self.hide_cell_tooltip()
        self.toggle_match_button.configure(text="Показать найденные артикулы")
        if hasattr(self, "save_button"):
            self.save_button.configure(state="disabled")
            self.preview_tree.delete(*self.preview_tree.get_children())
            self.preview_tree.configure(columns=(), displaycolumns=())

    def preview_matches(self):
        path = self.input_file.get()
        if not path or not os.path.isfile(path):
            messagebox.showerror("Ошибка", "Сначала выберите Excel-файл.")
            return
        selected_info = [self.info_listbox.get(i) for i in range(self.info_listbox.size())]
        search_name = self.search_column.get()
        lookup_name = self.lookup_column.get()
        if not search_name or not lookup_name or not selected_info:
            messagebox.showerror(
                "Ошибка",
                "Для поиска выберите оба столбца с артикулами и хотя бы один столбец с информацией."
            )
            return

        try:
            df = pd.read_excel(path)
            search_col = find_column(df, search_name)
            lookup_col = find_column(df, lookup_name)
            info_cols = [find_column(df, name) for name in selected_info]
            if search_col is None or lookup_col is None or any(column is None for column in info_cols):
                messagebox.showerror("Ошибка", "Один или несколько выбранных столбцов отсутствуют в файле.")
                return

            normalize = self.normalize_articles.get()
            lookup = {}
            for article, values in zip(
                df[lookup_col].tolist(),
                df[info_cols].itertuples(index=False, name=None)
            ):
                key = self.normalize_article(article, normalize)
                if key and key not in lookup:
                    lookup[key] = (article, values)

            result = df.copy()
            existing_names = {str(column) for column in result.columns}

            def unique_output_name(base_name):
                output_name = base_name
                suffix = 2
                while output_name in existing_names:
                    output_name = f"{base_name}_{suffix}"
                    suffix += 1
                existing_names.add(output_name)
                return output_name

            output_columns = []
            for name in selected_info:
                output_columns.append(unique_output_name(f"{name}_найдено"))

            appended_values = [[] for _ in selected_info]
            matched_articles = []
            match_count = 0
            for article in df[search_col].tolist():
                key = self.normalize_article(article, normalize)
                match = lookup.get(key) if key else None
                if match is None:
                    matched_article = "не найдено" if normalize else "Не найдено"
                    values = ("Не найдено",) * len(selected_info)
                else:
                    matched_article, values = match
                    if normalize:
                        matched_article = self.normalize_article(matched_article)
                    match_count += 1
                for index, value in enumerate(values):
                    appended_values[index].append(value)
                matched_articles.append(matched_article)

            for name, values in zip(output_columns, appended_values):
                result[name] = values
            matched_article_column = unique_output_name("Артикул найденного сопоставления")
            search_column_index = result.columns.get_loc(search_col)
            result.insert(search_column_index + 1, matched_article_column, matched_articles)
            ordered_columns = [column for column in result.columns if column not in output_columns]
            info_insert_index = ordered_columns.index(matched_article_column) + 1
            ordered_columns[info_insert_index:info_insert_index] = output_columns
            result = result[ordered_columns]

            self.result_df = result
            self.preview_headers = [str(column) for column in result.columns]
            self.match_column_index = result.columns.get_loc(matched_article_column)
            self.preview_rows = [
                [self.display_value(value) for value in result.iloc[row_index].tolist()]
                for row_index in range(min(100, len(result)))
            ]
            self.match_column_visible = False
            self.toggle_match_button.configure(text="Показать найденные артикулы")
            self.show_preview()
            self.save_button.configure(state="normal")
            self.summary.set(f"Совпадений: {match_count} из {len(df)}  |  показаны первые {min(100, len(df))}")
            self.app.status.set(f"Найдено соответствий: {match_count} из {len(df)}")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))

    def show_preview(self):
        rows = self.preview_tree.get_children()
        if rows:
            self.preview_tree.delete(*rows)
        self.preview_column_ids = [f"column_{index}" for index in range(len(self.preview_headers))]
        visible_columns = [
            column for index, column in enumerate(self.preview_column_ids)
            if self.match_column_visible or index != self.match_column_index
        ]
        self.visible_preview_column_ids = visible_columns
        self.preview_tree.configure(columns=self.preview_column_ids, displaycolumns=visible_columns)
        for column, heading in zip(self.preview_column_ids, self.preview_headers):
            self.preview_tree.heading(column, text=heading)
            self.preview_tree.column(
                column, width=self.column_widths.get(heading, 150), minwidth=90, stretch=False
            )
        for row in self.preview_rows:
            self.preview_tree.insert("", "end", values=row)

    def remember_column_widths(self, event):
        if self.preview_tree.identify_region(event.x, event.y) != "separator":
            return
        for column, heading in zip(self.preview_column_ids, self.preview_headers):
            self.column_widths[heading] = self.preview_tree.column(column, "width")

    def toggle_match_articles(self):
        if not self.preview_column_ids:
            return
        self.match_column_visible = not self.match_column_visible
        visible_columns = [
            column for index, column in enumerate(self.preview_column_ids)
            if self.match_column_visible or index != self.match_column_index
        ]
        self.visible_preview_column_ids = visible_columns
        self.preview_tree.configure(displaycolumns=visible_columns)
        text = "Скрыть найденные артикулы" if self.match_column_visible else "Показать найденные артикулы"
        self.toggle_match_button.configure(text=text)

    def show_cell_tooltip(self, event):
        row = self.preview_tree.identify_row(event.y)
        displayed_column = self.preview_tree.identify_column(event.x)
        if not row or displayed_column == "#0":
            self.hide_cell_tooltip()
            return
        display_index = int(displayed_column[1:]) - 1
        if display_index >= len(self.visible_preview_column_ids):
            self.hide_cell_tooltip()
            return
        column = self.visible_preview_column_ids[display_index]
        cell_index = self.preview_column_ids.index(column)
        values = self.preview_tree.item(row, "values")
        if cell_index >= len(values) or not values[cell_index]:
            self.hide_cell_tooltip()
            return

        cell = (row, column)
        if cell != self.tooltip_cell:
            self.hide_cell_tooltip()
            window = tk.Toplevel(self.app.root)
            window.wm_overrideredirect(True)
            window.attributes("-topmost", True)
            window.bind("<FocusIn>", lambda _e: self.preview_tree.focus_set())
            label = tk.Label(
                window,
                text=str(values[cell_index]),
                justify="left",
                wraplength=600,
                background="#fffbd6",
                relief="solid",
                borderwidth=1,
                padx=6,
                pady=4
            )
            label.pack()
            self.cell_tooltip_window = window
            self.tooltip_cell = cell
            window.update_idletasks()

        self.cell_tooltip_window.geometry(f"+{event.x_root + 18}+{event.y_root + 18}")

    def hide_cell_tooltip(self, _event=None):
        window = self.cell_tooltip_window
        self.cell_tooltip_window = None
        self.tooltip_cell = None
        if window is not None:
            try:
                if window.winfo_exists():
                    window.destroy()
            except tk.TclError:
                pass

    def set_preview_cell(self, event):
        row = self.preview_tree.identify_row(event.y)
        displayed_column = self.preview_tree.identify_column(event.x)
        if not row or displayed_column == "#0":
            return
        display_index = int(displayed_column[1:]) - 1
        if display_index >= len(self.visible_preview_column_ids):
            return
        self.preview_cell = (row, self.visible_preview_column_ids[display_index])
        self.preview_tree.focus(row)
        self.preview_tree.selection_set(row)
        self.preview_tree.focus_set()

    def is_copy_event(self, event):
        keysym = (event.keysym or "").lower()
        char = (getattr(event, "char", "") or "").lower()
        if sys.platform.startswith("win"):
            c_keycode = 67
        elif sys.platform == "darwin":
            c_keycode = 8
        else:
            c_keycode = 54

        return (
            event.keycode == c_keycode
            or keysym in ("c", "cyrillic_es")
            or char in ("c", "с", "\x03")
        )

    def on_ctrl_key(self, event):
        modifier_mask = 0x8 if sys.platform == "darwin" else 0x4
        if not event.state & modifier_mask or not self.is_copy_event(event):
            return

        try:
            focus = self.app.root.focus_get()
        except KeyError:
            focus = None
        try:
            under_pointer = self.app.root.winfo_containing(event.x_root, event.y_root)
        except (KeyError, tk.TclError):
            under_pointer = None

        if focus is self.preview_tree or under_pointer is self.preview_tree:
            return self.copy_selected_cell()

        if isinstance(focus, (tk.Entry, ttk.Entry, ttk.Combobox)):
            focus.event_generate("<<Copy>>")
            return "break"

    def copy_selected_cell(self, _event=None):
        if self.preview_cell is None:
            row = self.preview_tree.focus()
            if not row or not self.visible_preview_column_ids:
                return "break"
            self.preview_cell = (row, self.visible_preview_column_ids[0])
        row, column = self.preview_cell
        values = self.preview_tree.item(row, "values")
        try:
            value = values[self.preview_column_ids.index(column)]
            self.app.root.clipboard_clear()
            self.app.root.clipboard_append(str(value))
            self.app.root.update_idletasks()
            self.app.status.set("Ячейка скопирована")
        except (IndexError, ValueError):
            pass
        return "break"

    def open_export_window(self):
        if self.result_df is None:
            messagebox.showwarning("Внимание", "Сначала сформируйте предпросмотр.")
            return
        if self.export_window is not None and self.export_window.winfo_exists():
            self.export_window.lift()
            return

        window = tk.Toplevel(self.app.root)
        self.export_window = window
        window.title("Формирование конечного файла")
        window.geometry("520x600")
        window.minsize(420, 400)
        window.transient(self.app.root)

        ttk.Label(window, text="Выберите столбцы, которые нужно оставить:").pack(anchor="w", padx=12, pady=(12, 4))
        select_row = ttk.Frame(window)
        select_row.pack(fill="x", padx=12, pady=(0, 4))
        ttk.Button(select_row, text="Выбрать все", command=lambda: self.set_export_selection(True)).pack(side="left")
        ttk.Button(select_row, text="Снять выбор", command=lambda: self.set_export_selection(False)).pack(side="left", padx=6)

        list_frame = ttk.Frame(window)
        list_frame.pack(fill="both", expand=True, padx=12, pady=(0, 8))
        canvas = tk.Canvas(list_frame, highlightthickness=0)
        scrollbar = ttk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
        self.export_columns_frame = ttk.Frame(canvas)
        self.export_columns_frame.bind(
            "<Configure>",
            lambda _event: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        canvas.create_window((0, 0), window=self.export_columns_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.export_vars = []
        for index, column in enumerate(self.result_df.columns):
            variable = tk.BooleanVar(master=window, value=True)
            self.export_vars.append(variable)
            ttk.Checkbutton(
                self.export_columns_frame,
                text=str(column),
                variable=variable
            ).pack(anchor="w")

        self.export_unicode = tk.BooleanVar(master=window, value=False)
        ttk.Checkbutton(
            window,
            text="Дополнительно создать TXT в формате Unicode",
            variable=self.export_unicode
        ).pack(anchor="w", padx=12)
        ttk.Label(
            window,
            text="Кодировка UTF-16 LE (с BOM), столбцы разделяются табуляцией.",
            foreground="#555",
            wraplength=480
        ).pack(anchor="w", padx=32, pady=(0, 8))
        ttk.Button(window, text="Сформировать и сохранить", command=self.create_final_file).pack(
            anchor="e", padx=12, pady=(0, 12)
        )

    def set_export_selection(self, selected):
        for variable in self.export_vars:
            variable.set(selected)

    def create_final_file(self):
        if self.result_df is None:
            messagebox.showwarning("Внимание", "Сначала сформируйте предпросмотр.")
            return
        selected_columns = [index for index, variable in enumerate(self.export_vars) if variable.get()]
        if not selected_columns:
            messagebox.showwarning("Внимание", "Выберите хотя бы один столбец для итогового файла.")
            return

        unicode_export = self.export_unicode.get()
        extension = ".xlsx"
        default_name = f"{Path(self.input_file.get()).stem}_matched{extension}"
        path = filedialog.asksaveasfilename(
            title="Сохранить итоговый файл",
            defaultextension=extension,
            initialfile=default_name,
            filetypes=[("Excel files", "*.xlsx")]
        )
        if not path:
            return
        output_path = Path(path)
        if output_path.suffix.lower() != extension:
            output_path = output_path.with_suffix(extension)
        unicode_path = output_path.with_suffix(".txt")
        if unicode_export and unicode_path.exists() and not messagebox.askyesno(
            "Подтверждение", f"Файл уже существует:\n{unicode_path}\n\nЗаменить его?"
        ):
            return
        try:
            selected_df = self.result_df.iloc[:, selected_columns]
            selected_df.to_excel(output_path, index=False)
            if unicode_export:
                with open(unicode_path, "w", encoding="utf-16-le", newline="") as output_file:
                    output_file.write("\ufeff")
                    selected_df.to_csv(output_file, sep="\t", index=False, lineterminator="\r\n")
            saved_files = [str(output_path)]
            if unicode_export:
                saved_files.append(str(unicode_path))
            self.app.status.set(f"Сохранено: {output_path.name}" + (f" и {unicode_path.name}" if unicode_export else ""))
            messagebox.showinfo("Готово", "Сохранены файлы:\n" + "\n".join(saved_files))
            self.export_window.destroy()
            self.export_window = None
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))
