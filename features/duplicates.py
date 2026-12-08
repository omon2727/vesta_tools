import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import os
import pandas as pd
from features.excel_columns import find_column, read_excel_columns

class DuplicatesFeature:
    def __init__(self, app):
        self.app = app
        self.input_file = tk.StringVar()
        self.dup_col = tk.StringVar()

    def build_ui(self, parent):
        frame = ttk.LabelFrame(parent, text="Удалить дубликаты артикулов", padding=15)
        frame.pack(fill="both", expand=True)

        row = ttk.Frame(frame)
        row.pack(fill="x")
        ttk.Entry(row, textvariable=self.input_file, width=70).pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Обзор...", command=self.browse_file).pack(side="left")

        ttk.Label(frame, text="Столбец для проверки на дубликаты:").pack(anchor="w", pady=(12, 4))
        self.dup_col_combo = ttk.Combobox(frame, textvariable=self.dup_col, state="readonly", width=50)
        self.dup_col_combo.pack(anchor="w")

        ttk.Label(frame, text="Оставляет только первое вхождение, остальные строки удаляются",
                  foreground="#555").pack(anchor="w", pady=4)

        ttk.Button(frame, text="Удалить дубликаты",
                   command=self.remove_duplicates).pack(anchor="w", pady=15)

    def browse_file(self):
        path = filedialog.askopenfilename(
            title="Выберите Excel-файл",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")]
        )
        if path:
            try:
                columns = read_excel_columns(path)
                self.dup_col_combo["values"] = columns
                self.dup_col.set(columns[0] if columns else "")
                self.input_file.set(path)
                self.app.status.set(f"Выбран файл: {Path(path).name}  |  столбцов: {len(columns)}")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось прочитать столбцы Excel:\n{e}")

    def remove_duplicates(self):
        path = self.input_file.get()
        if not path or not os.path.exists(path):
            messagebox.showerror("Ошибка", "Сначала выберите существующий Excel-файл!")
            return
        try:
            df = pd.read_excel(path)
            col_name = self.dup_col.get()
            col = find_column(df, col_name)
            if col is None:
                messagebox.showerror("Ошибка", "Выберите столбец из списка после загрузки Excel-файла.")
                return
            before = len(df)
            df = df.drop_duplicates(subset=[col], keep="first")
            removed = before - len(df)
            extra_columns = ["brand", "avtoproizvoditel", "model", "tip"]
            for column in extra_columns:
                if column not in df.columns:
                    df[column] = ""
            df = df[[column for column in df.columns if column not in extra_columns] + extra_columns]
            out = Path(path).parent / f"{Path(path).stem}_no_duplicates{Path(path).suffix}"
            df.to_excel(out, index=False)
            self.app.status.set(f"Удалено: {removed}  |  Осталось: {len(df)}")
            messagebox.showinfo("Успех", f"Было: {before}\nУдалено: {removed}\nОсталось: {len(df)}\n\n{out}")
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))