"""Regression tests for the X Studio /? and help language dictionary."""
from __future__ import annotations

import gc
import tkinter as tk
import unittest
from unittest import mock

from xlang import dictionary as xd
from xlang import gui as xg
from xlang.driver import Compiler
from xlang.modes import HEADED, HEADLESS


class DictionaryDataTests(unittest.TestCase):
    def test_keys_and_statuses_are_unique_and_classified(self) -> None:
        keys = [entry.key for entry in xd.DICTIONARY_ENTRIES]
        self.assertEqual(len(keys), len(set(keys)))
        self.assertEqual(set(xd.DICTIONARY_BY_KEY), set(keys))
        self.assertGreaterEqual(sum(e.status == xd.READY for e in xd.DICTIONARY_ENTRIES), 10)
        for entry in xd.DICTIONARY_ENTRIES:
            self.assertIn(entry.status, {xd.READY, xd.REFERENCE}, entry.key)
            self.assertTrue(entry.title and entry.summary and entry.tagline, entry.key)

    def test_every_implemented_example_passes_the_real_front_end(self) -> None:
        compiler = Compiler()
        checked = 0
        for entry in xd.DICTIONARY_ENTRIES:
            if entry.status != xd.READY or not entry.example:
                continue
            with self.subTest(entry=entry.key):
                module = compiler.frontend(entry.example)
                self.assertTrue(module.statements or module.functions)
                checked += 1
        self.assertGreaterEqual(checked, 10)

    def test_ready_examples_use_new_headers_and_dif_is_correctly_named(self) -> None:
        modes = set()
        for entry in xd.DICTIONARY_ENTRIES:
            if entry.status != xd.READY or not entry.example:
                continue
            modes.add(Compiler().frontend(entry.example).mode)
            self.assertNotIn("#x headed", entry.example, entry.key)
        self.assertEqual(modes, {HEADED, HEADLESS})
        dif = xd.find_entry("dif")
        self.assertIsNotNone(dif)
        assert dif is not None
        self.assertEqual(dif.title, "dif · 定义函数")
        self.assertIn("不是“有界求和函数”这一独立函数名", dif.summary)
        self.assertIn("固定求和体", dif.tagline)
        self.assertIn("不等同于完整 dif", "\n".join(dif.notes))
        program = xd.find_entry("program")
        assert program is not None
        self.assertIn("#xiflook<...>", "\n".join(program.syntax))
        self.assertIn("#include<...>", "\n".join(program.syntax))

    def test_search_ranks_title_hits_before_passing_mentions(self) -> None:
        self.assertEqual(xd.search_entries("while")[0].key, "while")
        self.assertEqual(xd.search_entries("printif")[0].key, "printif")
        self.assertEqual(xd.search_entries("uiBOX")[0].key, "uibox")
        self.assertEqual(xd.search_entries("/?")[0].key, "commands")
        self.assertEqual(xd.search_entries("help")[0].key, "commands")
        self.assertEqual(xd.search_entries("没有这个条目"), ())
        self.assertEqual(len(xd.search_entries("   ")), len(xd.DICTIONARY_ENTRIES))

    def test_dictionary_distinguishes_available_from_documented_only(self) -> None:
        ready = {entry.key for entry in xd.search_entries("") if entry.status == xd.READY}
        for key in {"start", "int", "loint", "str", "len", "list", "variables", "ifs", "while", "for", "logical", "json.valid", "json.stringify", "json.decode_string", "dif", "uibox", "commands"}:
            self.assertIn(key, ready)
        planned = xd.find_entry("planned")
        self.assertIsNotNone(planned)
        assert planned is not None
        self.assertEqual(planned.status, xd.REFERENCE)
        text = planned.summary + "\n" + "\n".join(planned.notes)
        self.assertIn("尚未实现", text)
        self.assertIn("loint", text)
        self.assertIn("for", text)
        plain = xd.dictionary_text()
        self.assertIn("本版已实现", plain)
        self.assertIn("定义已登记 · 本版尚未实现", plain)

    def test_astdio_is_experimentally_ready_while_kernel_libraries_stay_reference(self) -> None:
        self.assertEqual(len(xd.DICTIONARY_ENTRIES), 44)
        for key in ("astdio.xh", "asdrd.xh", "asdrt.xh"):
            entry = xd.find_entry(key)
            self.assertIsNotNone(entry, key)
            assert entry is not None
            self.assertEqual(entry.example, "")
            self.assertEqual(entry.example_file, key)
            self.assertEqual(entry.initial, "A")
        astdio = xd.find_entry("astdio.xh")
        assert astdio is not None
        self.assertEqual(astdio.status, xd.READY)
        self.assertIn("基本库源码层与契约（实验性）", astdio.title)
        self.assertEqual(astdio.category, "基本库文件")
        self.assertEqual(astdio.initial, "A")
        for name in (
            "printif", "scunif", "ifinput", "andifs", "dif", "int", "loint",
            "float", "floats", "double", "str", "if", "ifs", "elif", "else",
            "for", "while", "list", "afts", "ifos", "rootos", "rtos",
        ):
            self.assertIn(name, "\n".join(astdio.syntax), name)
        self.assertIn("输入2项+数值/文本str 6重载为纯X包装", astdio.tagline)
        self.assertIn("契约独立文件", astdio.tagline)
        self.assertIn("不等于完整原始库", astdio.tagline)
        self.assertIn("默认原生实测17项", astdio.tagline)
        self.assertIn("公开 scunif/ifinput 是零参 dif 包装", astdio.summary)
        self.assertIn("当前可确认的默认原生导出", astdio.summary)
        self.assertIn("原始标准库尚不完整", astdio.summary)
        self.assertIn("六种重载也是 dif 包装", astdio.summary)
        self.assertIn("bool/any/list 的 str", astdio.summary)
        notes = "\n".join(astdio.notes)
        self.assertIn("浮点直接生成 x64/SSE 机器码", notes)
        self.assertIn("tools/audit_astdio.py", notes)

    def test_logical_operators_are_documented_as_available_language_syntax(self) -> None:
        entry = xd.find_entry("logical")
        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertEqual(entry.status, xd.READY)
        self.assertEqual(entry.category, "表达式")
        self.assertEqual(entry.initial, "L")
        compact = entry.title + "\n" + entry.tagline + "\n" + entry.summary + "\n" + "\n".join(entry.syntax + entry.notes)
        for word in ("&&", "||", "!", "and", "or", "not", "短路", "XV2030"):
            self.assertIn(word, compact)
        self.assertIn("", entry.example_file)
        for mode_text in ("#xiflook<>", "a < b && !(a == b)", "a == b || b > 0"):
            self.assertIn(mode_text, entry.example)
        self.assertIn("logical", {e.key for e in xd.search_entries("逻辑运算")})
        self.assertIn("logical", {e.key for e in xd.search_entries("&&")})
        planned = xd.find_entry("planned")
        assert planned is not None

        planned_text = planned.summary + "\n" + "\n".join(planned.notes)
        self.assertIn("逻辑运算", planned_text)
        self.assertNotIn("未实现：逻辑运算", planned_text)
        operators = xd.find_entry("operators")
        assert operators is not None
        self.assertNotIn("未接入的逻辑运算", operators.notes[-1])
        self.assertIn("logical", operators.notes[-1])
        for key in ("asdrd.xh", "asdrt.xh"):
            entry = xd.find_entry(key)
            assert entry is not None
            self.assertEqual(entry.status, xd.REFERENCE)
            self.assertEqual(entry.category, "内核编译库")
        asdrt = xd.find_entry("asdrt.xh")
        assert asdrt is not None
        self.assertIn("drdit", "\n".join(asdrt.syntax))
        self.assertIn("本版不可导入", asdrt.tagline)

    def test_link_statement_is_documented_with_only_confirmed_semantics(self) -> None:
        entry = xd.find_entry("link")
        assert entry is not None
        self.assertEqual(entry.status, xd.READY)
        self.assertEqual(entry.initial, "L")
        compact = entry.title + "\n" + entry.tagline + "\n" + entry.summary + "\n" + "\n".join(
            entry.syntax + entry.notes
        )
        for word in ("=&=", "全角逗号", "1，2", "XV2031", "XV3403", "extra_definitions"):
            self.assertIn(word, compact)
        self.assertIn("1 & 2", entry.example)
        self.assertIn("3 =&= 4", entry.example)
        self.assertIn("link", {e.key for e in xd.search_entries("=&=")})
        self.assertIn("link", {e.key for e in xd.search_entries("链接")})

    def test_json_valid_is_documented_as_extra_native_json_first_slice(self) -> None:
        entry = xd.find_entry("json.valid")
        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertEqual(entry.status, xd.READY)
        self.assertEqual(entry.category, "通用 JSON")
        self.assertEqual(entry.initial, "J")
        compact = entry.title + "\n" + entry.summary + "\n" + "\n".join(entry.syntax + entry.notes)
        for word in ("RFC 8259", "bool", "不占 astdio.xh", "17 项", "不解码", "不检查", "1024"):
            self.assertIn(word, compact)
        self.assertEqual(entry.example_file, "")
        self.assertIn("json.valid(good)", entry.example)
        self.assertIn("json.valid", {e.key for e in xd.search_entries("json.valid")})

    def test_json_stringify_is_documented_as_native_string_serializer_not_full_encoder(self) -> None:
        entry = xd.find_entry("json.stringify")
        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertEqual(entry.status, xd.READY)
        self.assertEqual(entry.category, "通用 JSON")
        self.assertEqual(entry.initial, "J")
        compact = entry.title + "\n" + entry.tagline + "\n" + entry.summary + "\n" + "\n".join(entry.syntax + entry.notes)
        for word in ("RFC 8259", "str -> str", "不占 astdio.xh", "17 项", "不调用 Python",
                     "不强制 ASCII", "pretty-print", "不表示完整标准库"):
            self.assertIn(word, compact)
        self.assertEqual(entry.example_file, "")
        self.assertIn("json.stringify(original)", entry.example)
        self.assertEqual(xd.search_entries("json.stringify")[0].key, "json.stringify")

    def test_json_decode_string_is_documented_as_scalar_lexer_with_strict_surrogates(self) -> None:
        entry = xd.find_entry("json.decode_string")
        self.assertIsNotNone(entry)
        assert entry is not None
        self.assertEqual(entry.status, xd.READY)
        self.assertEqual(entry.category, "通用 JSON")
        self.assertEqual(entry.initial, "J")
        compact = entry.title + "\n" + entry.tagline + "\n" + entry.summary + "\n" + "\n".join(entry.syntax + entry.notes)
        for word in ("RFC 8259", "str -> str", "不占 astdio.xh", "17 项", "不调用 Python",
                     "代理", "XNAT07", "不是完整 JSON", "有意不同"):
            self.assertIn(word, compact)
        self.assertEqual(entry.example_file, "")
        self.assertIn("json.decode_string(encoded)", entry.example)
        self.assertEqual(xd.search_entries("json.decode_string")[0].key, "json.decode_string")

    def test_examples_cover_named_file_and_no_file_and_filenames_are_searchable(self) -> None:
        ready = [entry for entry in xd.DICTIONARY_ENTRIES if entry.status == xd.READY and entry.example]
        self.assertTrue(any(entry.example_file for entry in ready))
        self.assertTrue(any(not entry.example_file for entry in ready))
        self.assertEqual(xd.find_entry("start").example_file, "hello.x")
        self.assertEqual(xd.find_entry("while").example_file, "")
        for key in ("astdio.xh", "asdrd.xh", "asdrt.xh"):
            self.assertEqual(xd.search_entries(key)[0].key, key)
        self.assertEqual(xd.search_entries("hello.x")[0].key, "start")
        self.assertEqual(xd.search_entries("asdrt.xh")[0].key, "asdrt.xh")


class DictionaryUiTests(unittest.TestCase):
    def setUp(self) -> None:
        try:
            self.app = xg.XStudio()
            self.app.withdraw()
            self.app.update()
        except tk.TclError as exc:
            self.skipTest(f"Tk display unavailable: {exc}")

    def tearDown(self) -> None:
        try:
            for after_id in self.app.tk.call("after", "info"):
                self.app.after_cancel(after_id)
            self.app.destroy()
        except tk.TclError:
            pass
        self.app = None
        # Collect Tk widget cycles on the main thread, never in a late GC
        # pass triggered by some unrelated compiler worker.
        gc.collect()

    def _submit(self, command: str) -> None:
        self.app.command_var.set(command)
        self.app._submit_command()
        self.app.update()

    def test_placeholder_is_visible_but_not_a_command(self) -> None:
        self.assertEqual(self.app.command_entry.get(), xg.COMMAND_HINT)
        self.assertIn("/?", xg.COMMAND_HINT)
        self.assertIn("help", xg.COMMAND_HINT)
        initial = self.app.output.get("1.0", "end")
        self.assertIn("/? 或 help", initial)
        self.app._submit_command()  # Enter on untouched placeholder does nothing.
        self.app.update()
        self.assertIsNone(self.app._dictionary_window)

    def test_both_commands_open_one_searchable_dictionary_and_keep_output(self) -> None:
        self._submit("help")
        window = self.app._dictionary_window
        self.assertIsNotNone(window)
        assert window is not None
        self.assertEqual(window.title(), "X 语言字典 · X v0.1.1 Beta")
        self.assertTrue(window.winfo_exists())
        detail = window.detail.get("1.0", "end")
        self.assertIn("快速开始 · 第一个 X 程序", detail)
        self.assertIn("本版已实现", detail)

        window.search_var.set("while")
        self.app.update()
        self.assertEqual(window._shown[0].key, "while")
        self.assertEqual(window.index_list.get(0).strip(), "●  while · 当型循环")
        detail = window.detail.get("1.0", "end")
        self.assertIn("while · 当型循环", detail)
        self.assertIn("while 条件:", detail)

        window.search_var.set("不存在zzz")
        self.app.update()
        self.assertEqual(window._shown, ())
        self.assertIn("没有找到匹配条目", window.detail.get("1.0", "end"))

        output_before = self.app.output.get("1.0", "end-1c")
        self._submit("/?")  # Case-sensitive command; also clears the filter.
        self.assertIs(self.app._dictionary_window, window)
        self.assertEqual(window.search_var.get(), "")
        self.assertEqual(window._shown[0].key, "start")
        output_after = self.app.output.get("1.0", "end-1c")
        self.assertIn(output_before, output_after)
        self.assertIn("已调出 X 语言字典", output_after)

        self._submit("  HELP  ")
        self.assertIs(self.app._dictionary_window, window)
        self.assertIn("已调出 X 语言字典", self.app.output.get("1.0", "end-1c"))

    def test_unknown_command_hints_without_clearing_or_executing(self) -> None:
        before = self.app.output.get("1.0", "end-1c")
        self._submit("holp")
        self.assertIsNone(self.app._dictionary_window)
        after = self.app.output.get("1.0", "end-1c")
        self.assertTrue(after.startswith(before))
        self.assertIn("未知命令", after)
        self.assertIn("/? 或 help", after)
        self.assertEqual(self.app.command_var.get(), "")

    def test_closed_dictionary_reopens_as_a_fresh_window(self) -> None:
        self._submit("/?")
        old = self.app._dictionary_window
        self.assertIsNotNone(old)
        assert old is not None
        old.close()
        self.app.update()
        self.assertIsNone(self.app._dictionary_window)
        self._submit("help")
        new = self.app._dictionary_window
        self.assertIsNotNone(new)
        assert new is not None
        self.assertIsNot(new, old)
        self.assertTrue(new.winfo_exists())

    def test_dictionary_index_stacks_by_initial_and_toggles_groups(self) -> None:
        self._submit("help")
        window = self.app._dictionary_window
        self.assertIsNotNone(window)
        assert window is not None
        self.assertEqual(window._current_key, "start")
        headers = [
            (index, window._row_groups[index])
            for index, entry in enumerate(window._row_entries) if entry is None
        ]
        letters = sorted({entry.initial for entry in xd.DICTIONARY_ENTRIES})
        self.assertEqual([letter for _index, letter in headers], letters)
        # The new fixed literal ^// belongs to the leading punctuation stack;
        # only A and S start expanded, so it is compact by default.
        self.assertEqual(headers[0][1], "#")
        self.assertTrue(window.index_list.get(0).startswith(" ▶  #"))
        a_row = next(index for index, letter in headers if letter == "A")
        self.assertTrue(window.index_list.get(a_row).startswith(" ▼  A"))
        s_row = next(index for index, letter in headers if letter == "S")
        self.assertIn("▼  S", window.index_list.get(s_row))
        # A and S start open; other stacks are compact headers.
        self.assertEqual(
            {entry.key for entry in window._row_entries if entry and entry.initial == "A"},
            {"astdio.xh", "asdrd.xh", "asdrt.xh"},
        )
        c_row = next(index for index, letter in headers if letter == "C")
        self.assertTrue(window.index_list.get(c_row).startswith(" ▶  C"))
        # A click on a letter header is consumed by the accordion handler.
        with mock.patch.object(window.index_list, "nearest", return_value=c_row):
            self.assertEqual(window._on_index_click(mock.Mock(y=0)), "break")
        self.assertIn("commands", {entry.key for entry in window._row_entries if entry})
        # The original keyboard path still invokes the same toggle API.
        window._toggle_group("C")
        c_row = next(index for index, entry in enumerate(window._row_entries) if entry is None and window._row_groups[index] == "C")
        self.assertTrue(window.index_list.get(c_row).startswith(" ▶  C"))

        # Searching temporarily ignores the stacks and shows every hit with a
        # header only when there is more than one initial.
        window.search_var.set("while")
        self.app.update()
        self.assertEqual(window._shown[0].key, "while")
        self.assertEqual(window._row_entries[0].key, "while")
        window.search_var.set("")
        self.app.update()
        self.assertEqual(window._current_key, "start")

    def test_dictionary_examples_mark_file_and_no_file_and_reference_boundary(self) -> None:
        self._submit("help")
        window = self.app._dictionary_window
        assert window is not None
        window.show("start")
        detail = window.detail.get("1.0", "end")
        self.assertIn("带文件示意（hello.x）", detail)
        self.assertNotIn("定义登记示意", detail)
        window.show("while")
        detail = window.detail.get("1.0", "end")
        self.assertIn("无文件片段", detail)
        self.assertNotIn("带文件示意", detail)
        window.show("astdio.xh")
        detail = window.detail.get("1.0", "end")
        self.assertIn("基本库源码层与契约（实验性）", detail)
        self.assertIn("输入2项+数值/文本str 6重载为纯X包装", detail)
        self.assertIn("六种数值/文本重载已从内建调用特判迁出", detail)
        self.assertIn("bool/any/list 的 str", detail)
        self.assertIn("默认原生实测17项", detail)
        self.assertIn("本版已实现", detail)
        self.assertIn("不等于完整原始库", detail)
        self.assertIn("浮点直接生成 x64/SSE 机器码", detail)
        self.assertIn("tools/audit_astdio.py", detail)
        self.assertNotIn("定义登记示意", detail)
        self.assertNotIn("带文件示意", detail)


if __name__ == "__main__":
    unittest.main()
