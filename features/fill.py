import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import os
import pandas as pd
from features.excel_columns import find_column, read_excel_columns

class FillFeature:
    def __init__(self, app):
        self.app = app
        self.input_file = tk.StringVar()

    def build_ui(self, parent):
        frame = ttk.LabelFrame(parent, text="Заполнить иерархические пустые ячейки", padding=15)
        frame.pack(fill="both", expand=True)

        row = ttk.Frame(frame)
        row.pack(fill="x")
        ttk.Entry(row, textvariable=self.input_file, width=70).pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Обзор...", command=self.browse_file).pack(side="left")

        ttk.Label(frame, text="Столбцы для заполнения (можно выбрать несколько):").pack(anchor="w", pady=(12, 4))
        list_frame = ttk.Frame(frame)
        list_frame.pack(fill="x", pady=(0, 4))
        scrollbar = ttk.Scrollbar(list_frame)
        scrollbar.pack(side="right", fill="y")
        self.cols_listbox = tk.Listbox(
            list_frame, selectmode=tk.EXTENDED, height=8,
            yscrollcommand=scrollbar.set, exportselection=False
        )
        self.cols_listbox.pack(side="left", fill="x", expand=True)
        scrollbar.config(command=self.cols_listbox.yview)

        ttk.Button(frame, text="Заполнить пустые ячейки",
                   command=self.fill_empty_cells).pack(anchor="w", pady=15)

    def browse_file(self):
        path = filedialog.askopenfilename(
            title="Выберите Excel-файл",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")]
        )
        if path:
            try:
                columns = read_excel_columns(path)
                self.cols_listbox.delete(0, tk.END)
                for column in columns:
                    self.cols_listbox.insert(tk.END, column)
                defaults = [
                    i for i, column in enumerate(columns)
                    if column.startswith(("section", "group")) or column == "engine"
                ]
                for index in defaults:
                    self.cols_listbox.selection_set(index)
                self.input_file.set(path)
                self.app.status.set(f"Выбран файл: {Path(path).name}  |  столбцов: {len(columns)}")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось прочитать столбцы Excel:\n{e}")

    def fill_empty_cells(self):
        path = self.input_file.get()
        if not path or not os.path.exists(path):
            messagebox.showerror("Ошибка", "Сначала выберите существующий Excel-файл!")
            return
        try:
            df = pd.read_excel(path)
            selected = [self.cols_listbox.get(i) for i in self.cols_listbox.curselection()]
            existing = [find_column(df, name) for name in selected]
            existing = [column for column in existing if column is not None]
            if not existing:
                messagebox.showerror("Ошибка", "Выберите один или несколько столбцов из списка.")
                return
            df[existing] = df[existing].ffill()
            out = Path(path).parent / f"{Path(path).stem}_filled{Path(path).suffix}"
            df.to_excel(out, index=False)
            self.app.status.set(f"Сохранено: {out.name}  |  строк: {len(df)}")
            messagebox.showinfo("Успех", f"Файл сохранён:\n{out}")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))