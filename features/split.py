import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
import os
import re
import pandas as pd
from features.excel_columns import find_column, read_excel_columns

class SplitFeature:
    def __init__(self, app):
        self.app = app
        self.input_file = tk.StringVar()
        self.split_column = tk.StringVar()

    def build_ui(self, parent):
        frame = ttk.LabelFrame(parent, text="Разделить файл по кодам", padding=15)
        frame.pack(fill="both", expand=True)

        row = ttk.Frame(frame)
        row.pack(fill="x")
        ttk.Entry(row, textvariable=self.input_file, width=70).pack(side="left", padx=(0, 8))
        ttk.Button(row, text="Обзор...", command=self.browse_file).pack(side="left")

        ttk.Label(frame, text="Столбец для разделения:").pack(anchor="w", pady=(12, 4))
        self.split_column_combo = ttk.Combobox(
            frame, textvariable=self.split_column, state="readonly", width=50
        )
        self.split_column_combo.pack(anchor="w", pady=(0, 6))

        ttk.Label(frame, text="Создаются отдельные файлы для каждого уникального значения выбранного столбца\n"
                              "(поддерживаются значения через запятую)",
                  foreground="#555").pack(anchor="w")

        ttk.Button(frame, text="Разделить файл",
                   command=self.split_by_code).pack(anchor="w", pady=15)

    def browse_file(self):
        path = filedialog.askopenfilename(
            title="Выберите Excel-файл",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")]
        )
        if path:
            try:
                columns = read_excel_columns(path)
                self.split_column_combo["values"] = columns
                preferred = next((name for name in ("engine", "body") if name in columns), "")
                self.split_column.set(preferred or (columns[0] if columns else ""))
                self.input_file.set(path)
                self.app.status.set(f"Выбран файл: {Path(path).name}  |  столбцов: {len(columns)}")
            except Exception as e:
                messagebox.showerror("Ошибка", f"Не удалось прочитать столбцы Excel:\n{e}")

    def split_by_code(self):
        path = self.input_file.get()
        if not path or not os.path.exists(path):
            messagebox.showerror("Ошибка", "Сначала выберите существующий Excel-файл!")
            return
        column_name = self.split_column.get()
        try:
            df = pd.read_excel(path)
            col = find_column(df, column_name)
            if col is None:
                messagebox.showerror("Ошибка", "Выберите столбец из списка после загрузки Excel-файла.")
                return
            df[col] = df[col].astype(str).str.strip()
            codes = set()
            for val in df[col].dropna():
                if val and val.lower() != "nan":
                    codes.update(c.strip() for c in val.split(",") if c.strip())
            codes = sorted(codes)
            if not codes:
                messagebox.showwarning("Внимание", "Значения не найдены")
                return
            if column_name == "engine":
                folder = "engines_split"
            elif column_name == "body":
                folder = "bodies_split"
            else:
                safe_column = re.sub(r'[\\/:*?"<>|]', "-", column_name)
                folder = f"{safe_column}_split"
            out_dir = Path(path).parent / folder
            out_dir.mkdir(exist_ok=True)
            created = []
            for code in codes:
                mask = df[col].apply(
                    lambda x: code in [c.strip() for c in str(x).split(",")]
                    if pd.notna(x) and str(x).lower() != "nan" else False
                )
                part = df[mask].copy()
                part[col] = code
                safe = re.sub(r'[\\/:*?"<>|]', "-", code)
                f = out_dir / f"{Path(path).stem}_{safe}.xlsx"
                part.to_excel(f, index=False)
                created.append(f"{f.name} ({len(part)})")
            self.app.status.set(f"Создано {len(created)} файлов → {folder}")
            messagebox.showinfo(
                "Успех",
                f"Создано файлов: {len(created)}\n\n" +
                "\n".join(created[:20]) +
                ("\n..." if len(created) > 20 else "") +
                f"\n\nПапка: {out_dir}"
            )
        except Exception as e:
            messagebox.showerror("Ошибка", str(e))