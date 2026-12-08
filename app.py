import tkinter as tk
from tkinter import ttk
from collections import OrderedDict
import sys
import os

from tooltip import ToolTip
from features.fill import FillFeature
from features.duplicates import DuplicatesFeature
from features.split import SplitFeature
from features.unique_articles import UniqueArticlesFeature
from features.normalize import NormalizeFeature
from features.search_move import SearchMoveFeature
from features.article_lookup import ArticleLookupFeature
from features.group_files import GroupFilesFeature

def resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

class VestaToolsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Vesta Parts Tools")
        self.root.geometry("1050x740")
        self.root.minsize(950, 680)

        try:
            self.root.iconbitmap(resource_path("logo.ico"))
        except Exception:
            pass

        self.status = tk.StringVar(value="Готов к работе")

        self.features = {
            "fill": FillFeature(self),
            "duplicates": DuplicatesFeature(self),
            "split": SplitFeature(self),
            "unique": UniqueArticlesFeature(self),
            "normalize": NormalizeFeature(self),
            "search_move": SearchMoveFeature(self),
            "article_lookup": ArticleLookupFeature(self),
            "group_files": GroupFilesFeature(self),
        }

        self.create_main_layout()
        self.root.bind("<Control-KeyPress>", self.handle_ctrl_shortcut, add="+")
        self.show_home()

    def create_main_layout(self):
        top_bar = ttk.Frame(self.root, padding=6)
        top_bar.pack(fill="x")
        ttk.Label(
            top_bar, textvariable=self.status,
            foreground="#1a5fb4", font=("Segoe UI", 9)
        ).pack(side="left")

        main = ttk.Frame(self.root)
        main.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        left = ttk.Frame(main, width=270)
        left.pack(side="left", fill="y", padx=(0, 12))
        left.pack_propagate(False)

        ttk.Label(left, text="Функции", font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=(0, 8))

        self.menu_items = OrderedDict([
            ("fill", (
                "1. Заполнить пустые ячейки",
                "Заполняет пустые ячейки в указанных столбцах\nзначением из предыдущей заполненной строки\n(иерархическое заполнение section*, group*, engine и т.д.)"
            )),
            ("duplicates", (
                "2. Удалить дубликаты",
                "Удаляет строки с повторяющимися значениями\nв выбранном столбце (например number*).\nОставляет только первое вхождение артикула."
            )),
            ("split", (
                "3. Разделить по кодам",
                "Разбивает Excel-файл на несколько файлов\nпо уникальным кодам двигателя (engine)\nили кузова (body). Поддерживает значения через запятую."
            )),
            ("unique", (
                "4. Уникальные артикулы из папки",
                "Сканирует папку с файлами, берёт имена файлов,\nубирает суффиксы _1, _2, _3... и собирает\nсписок уникальных артикулов."
            )),
            ("normalize", (
                "5. Нормализация названий",
                "Убирает из имён файлов пробелы, дефисы и точки.\nПоказывает список изменений перед применением.\nЕсть возможность откатить последнее переименование."
            )),
            ("search_move", (
                "6. Поиск и перемещение",
                "Загружает список артикулов, ищет соответствующие\nфайлы в папке и перемещает их в подпапку «найдено».\nПри совпадении имён добавляет _1, _2..."
            )),
            ("article_lookup", (
                "7. Поиск соответствий артикулов",
                "Сопоставляет артикулы между столбцами Excel,\nпоказывает предпросмотр и добавляет выбранные\nданные из найденных строк."
            )),
            ("group_files", (
                "8. Группировка файлов по папкам",
                "Рекурсивно сортирует файлы по имени и\nперемещает их в числовые папки указанного размера."
            )),
        ])

        for key, (title, tip) in self.menu_items.items():
            btn = ttk.Button(left, text=title, command=lambda k=key: self.show_feature(k))
            btn.pack(fill="x", pady=4)
            ToolTip(btn, tip)

        self.content_frame = ttk.Frame(main)
        self.content_frame.pack(side="left", fill="both", expand=True)

    def clear_content(self):
        for w in self.content_frame.winfo_children():
            w.destroy()

    def handle_ctrl_shortcut(self, event):
        if sys.platform.startswith("win"):
            a_keycode, c_keycode, v_keycode, backspace_keycode = 65, 67, 86, 8
        elif sys.platform == "darwin":
            a_keycode, c_keycode, v_keycode, backspace_keycode = 0, 8, 9, 51
        else:
            a_keycode, c_keycode, v_keycode, backspace_keycode = 38, 54, 55, 22

        modifier_mask = 0x8 if sys.platform == "darwin" else 0x4
        if not event.state & modifier_mask:
            return

        keysym = (event.keysym or "").lower()
        char = (getattr(event, "char", "") or "").lower()
        if keysym in ("backspace", "back_space") or event.keycode == backspace_keycode:
            virtual_event = "delete_previous_word"
        elif (
            event.keycode == a_keycode
            or keysym in ("a", "cyrillic_ef")
            or char in ("a", "ф", "\x01")
        ):
            virtual_event = None
        elif (
            event.keycode == c_keycode
            or keysym in ("c", "cyrillic_es")
            or char in ("c", "с", "\x03")
        ):
            virtual_event = "<<Copy>>"
        elif (
            event.keycode == v_keycode
            or keysym in ("v", "cyrillic_em")
            or char in ("v", "м", "\x16")
        ):
            virtual_event = "<<Paste>>"
        else:
            return

        try:
            focus = self.root.focus_get()
        except (KeyError, tk.TclError):
            return

        if virtual_event == "delete_previous_word":
            return self.delete_previous_word(focus)

        if virtual_event is None:
            if isinstance(focus, (tk.Entry, ttk.Entry, ttk.Combobox)):
                focus.selection_range(0, tk.END)
                focus.icursor(tk.END)
            elif isinstance(focus, tk.Text):
                focus.tag_add("sel", "1.0", "end-1c")
                focus.mark_set("insert", "end-1c")
            elif isinstance(focus, tk.Listbox) and focus.size():
                focus.selection_set(0, tk.END)
            elif isinstance(focus, ttk.Treeview):
                items = focus.get_children("")
                if items:
                    focus.selection_set(items)
            else:
                return
            return "break"

        if isinstance(focus, (tk.Entry, ttk.Entry, ttk.Combobox, tk.Text)):
            focus.event_generate(virtual_event)
            return "break"

    def delete_previous_word(self, widget):
        text_widgets = (tk.Entry, ttk.Entry, ttk.Combobox)
        if isinstance(widget, text_widgets):
            if str(widget.cget("state")) == "readonly":
                return "break"
            if widget.selection_present():
                widget.delete("sel.first", "sel.last")
                return "break"
            cursor = widget.index("insert")
            prefix = widget.get()[:cursor]
            start = self.previous_word_start(prefix)
            widget.delete(start, cursor)
            return "break"

        if isinstance(widget, tk.Text):
            selection = widget.tag_ranges("sel")
            if selection:
                widget.delete("sel.first", "sel.last")
                return "break"
            prefix = widget.get("1.0", "insert")
            start = self.previous_word_start(prefix)
            widget.delete(f"1.0 + {start} chars", "insert")
            return "break"

    @staticmethod
    def previous_word_start(text):
        start = len(text)
        while start and text[start - 1].isspace():
            start -= 1
        while start and not text[start - 1].isspace():
            start -= 1
        return start

    def show_home(self):
        self.clear_content()
        ttk.Label(
            self.content_frame,
            text="Выберите функцию в списке слева",
            font=("Segoe UI", 16, "bold")
        ).pack(anchor="w", pady=(20, 8))
        ttk.Label(
            self.content_frame,
            text="После выбора откроются настройки выбранной операции.",
            foreground="#555"
        ).pack(anchor="w")

    def show_feature(self, key):
        self.clear_content()
        self.features[key].build_ui(self.content_frame)