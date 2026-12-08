import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from app import VestaToolsApp
from features.normalize import NormalizeFeature
from features.unique_articles import UniqueArticlesFeature


class NormalizeCopyTests(unittest.TestCase):
    def test_double_underscore_rule_does_not_replace_two_pairs_in_odd_run(self):
        rules = [("__", "-")]
        self.assertEqual(NormalizeFeature.normalize_stem("_____", rules, False), "-___")
        self.assertEqual(NormalizeFeature.normalize_stem("____", rules, False), "-__")

    def test_each_replacement_rule_is_applied_once_per_filename(self):
        self.assertEqual(
            NormalizeFeature.normalize_stem("ABAB", [("A", "1"), ("B", "2")], False),
            "12AB",
        )
        self.assertEqual(NormalizeFeature.normalize_stem("X123X1", [("X", "Y")]), "X123Y1")

    def test_longer_underscore_rule_is_applied_once_without_reprocessing(self):
        rules = [("__", "-"), ("____", "__")]
        self.assertEqual(NormalizeFeature.normalize_stem("____", rules), "__")
        self.assertEqual(NormalizeFeature.normalize_stem("00a096302__020", rules, False), "00a096302-020")

    def test_replacement_source_is_preserved_when_suffix_is_longer_than_two_characters(self):
        rules = [("__", "_")]
        self.assertEqual(NormalizeFeature.normalize_stem("000050200__g6d0002", rules), "000050200__g6d0002")
        self.assertEqual(NormalizeFeature.normalize_stem("000050200__g6d0002", rules, False), "000050200_g6d0002")
        self.assertEqual(NormalizeFeature.normalize_stem("000050200__01", rules), "000050200_01")
        self.assertEqual(NormalizeFeature.normalize_stem("fooTOKEN123", [("TOKEN", "X")]), "fooTOKEN123")
        self.assertEqual(NormalizeFeature.normalize_stem("fooTOKEN12", [("TOKEN", "X")]), "fooX12")

    def test_long_suffix_preview_filter_matches_any_configured_source(self):
        rules = [("TOKEN", "X")]
        self.assertTrue(NormalizeFeature.has_long_suffix_match("fooTOKEN123", rules))
        self.assertFalse(NormalizeFeature.has_long_suffix_match("fooTOKEN12", rules))
        self.assertFalse(NormalizeFeature.has_long_suffix_match("fooOTHER123", rules))

    def test_ctrl_backspace_starts_before_previous_word_and_spaces(self):
        self.assertEqual(VestaToolsApp.previous_word_start("one two  "), 4)

    def test_ctrl_c_with_russian_layout_copies_selected_preview_row(self):
        root = Mock()
        listbox = Mock()
        listbox.winfo_exists.return_value = True
        listbox.curselection.return_value = (0,)
        listbox.get.return_value = "old name.jpg  →  oldname.jpg"
        root.focus_get.return_value = listbox
        root.winfo_containing.return_value = listbox

        feature = NormalizeFeature.__new__(NormalizeFeature)
        feature.app = SimpleNamespace(root=root, status=Mock())
        feature.listbox = listbox
        event = SimpleNamespace(
            keycode=0,
            keysym="Cyrillic_es",
            char="с",
            state=0x4,
            x_root=10,
            y_root=10,
        )

        result = feature.on_ctrl_key(event)

        self.assertEqual(result, "break")
        root.clipboard_clear.assert_called_once_with()
        root.clipboard_append.assert_called_once_with("old name.jpg  →  oldname.jpg")
        root.update_idletasks.assert_called_once_with()

    def test_unique_article_ctrl_c_with_russian_layout_copies_one_selected_item(self):
        root = Mock()
        listbox = Mock()
        listbox.winfo_exists.return_value = True
        listbox.curselection.return_value = (0,)
        listbox.get.return_value = "000001-0006"
        root.focus_get.return_value = listbox
        root.winfo_containing.return_value = listbox

        feature = UniqueArticlesFeature.__new__(UniqueArticlesFeature)
        feature.app = SimpleNamespace(root=root, status=Mock())
        feature.unique_listbox = listbox
        event = SimpleNamespace(
            keycode=0,
            keysym="Cyrillic_es",
            char="с",
            state=0x4,
            x_root=10,
            y_root=10,
        )

        result = feature.on_ctrl_key(event)

        self.assertEqual(result, "break")
        root.clipboard_clear.assert_called_once_with()
        root.clipboard_append.assert_called_once_with("000001-0006")
        root.update_idletasks.assert_called_once_with()
