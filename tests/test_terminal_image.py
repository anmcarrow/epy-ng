import base64
import curses
import io
from types import SimpleNamespace
from unittest.mock import Mock

import pytest
from PIL import Image

from epy_reader.models import Key, NoUpdate
from epy_reader.reader import Reader
from epy_reader.terminal_image import (
    image_to_symbols,
    is_supported_image,
    supports_iterm_preview,
    write_iterm_image,
)

PNG = b"\x89PNG\r\n\x1a\nexample"


@pytest.mark.parametrize(
    "env,is_tty,expected",
    [
        ({"TERM_PROGRAM": "iTerm.app"}, True, True),
        ({"TERM_PROGRAM": "iTerm.app"}, False, False),
        ({"TERM_PROGRAM": "iTerm.app", "TMUX": "session"}, True, False),
        ({"TERM_PROGRAM": "iTerm.app", "STY": "session"}, True, False),
        ({"TERM_PROGRAM": "Apple_Terminal"}, True, False),
        ({}, True, False),
    ],
)
def test_preview_only_for_supported_terminal(env, is_tty, expected):
    assert supports_iterm_preview(env, is_tty) is expected


def test_preview_emits_bounded_image_sequence():
    stream = io.BytesIO()
    write_iterm_image(stream, PNG, 10, 30)
    assert stream.getvalue() == (
        b"\x1b[H\x1b]1337;File=inline=1;width=30;height=10:" + base64.b64encode(PNG) + b"\x07"
    )


@pytest.mark.parametrize("data", [b"", b"not an image", b"\x1b]1337;File=evil"])
def test_preview_rejects_non_images(data):
    assert not is_supported_image(data)
    with pytest.raises(ValueError, match="Unsupported"):
        write_iterm_image(io.BytesIO(), data, 10, 30)


def test_preview_rejects_oversized_images(monkeypatch):
    monkeypatch.setattr("epy_reader.terminal_image.MAX_IMAGE_BYTES", 8)
    with pytest.raises(ValueError, match="Unsupported"):
        write_iterm_image(io.BytesIO(), PNG, 10, 30)


def test_reader_displays_preview_and_restores_screen(monkeypatch):
    reader = object.__new__(Reader)
    reader.setting = SimpleNamespace(InlineImagePreview=True)
    reader.symbol_image_preview = False
    reader.screen = Mock()
    reader.screen.getmaxyx.return_value = (24, 80)
    board = Mock()
    board.getch.return_value = Key("q")
    output = io.BytesIO()
    monkeypatch.setenv("TERM_PROGRAM", "iTerm.app")
    monkeypatch.delenv("TMUX", raising=False)
    monkeypatch.delenv("STY", raising=False)
    with monkeypatch.context() as patch:
        patch.setattr(
            "epy_reader.reader.sys.stdout",
            SimpleNamespace(isatty=lambda: True, buffer=output),
        )
        assert isinstance(reader.open_image(board, "image.png", PNG), NoUpdate)
    assert base64.b64encode(PNG) in output.getvalue()
    assert reader.screen.clear.call_count == 2
    assert reader.screen.refresh.call_count == 2


def test_reader_clears_preview_when_input_fails(monkeypatch):
    reader = object.__new__(Reader)
    reader.setting = SimpleNamespace(InlineImagePreview=True)
    reader.symbol_image_preview = False
    reader.screen = Mock()
    reader.screen.getmaxyx.return_value = (24, 80)
    board = Mock()
    board.getch.side_effect = RuntimeError("input failed")
    monkeypatch.setenv("TERM_PROGRAM", "iTerm.app")
    monkeypatch.delenv("TMUX", raising=False)
    monkeypatch.delenv("STY", raising=False)
    with monkeypatch.context() as patch:
        patch.setattr(
            "epy_reader.reader.sys.stdout",
            SimpleNamespace(isatty=lambda: True, buffer=io.BytesIO()),
        )
        with pytest.raises(RuntimeError, match="input failed"):
            reader.open_image(board, "image.png", PNG)
    assert reader.screen.clear.call_count == 2


@pytest.mark.parametrize(
    "tmux,data",
    [("session", PNG), ("", b"unsupported format")],
)
def test_reader_falls_back_to_external_viewer(monkeypatch, tmux, data):
    reader = object.__new__(Reader)
    reader.setting = SimpleNamespace(InlineImagePreview=True)
    reader.symbol_image_preview = False
    reader.screen = Mock()
    board = Mock()
    board.getch.return_value = Key("q")
    viewer = Mock(return_value=0)
    monkeypatch.setattr(Reader, "image_viewer", property(lambda _: "viewer"))
    monkeypatch.setattr("epy_reader.reader.subprocess.call", viewer)
    monkeypatch.setenv("TERM_PROGRAM", "iTerm.app")
    monkeypatch.setenv("TMUX", tmux)
    monkeypatch.delenv("STY", raising=False)
    output = io.BytesIO()
    with monkeypatch.context() as patch:
        patch.setattr(
            "epy_reader.reader.sys.stdout",
            SimpleNamespace(isatty=lambda: True, buffer=output),
        )
        assert reader.open_image(board, "image.png", data) == Key("q")
    assert output.getvalue() == b""
    viewer.assert_called_once()


def make_image(fmt, size=(40, 40), color="white"):
    stream = io.BytesIO()
    Image.new("RGB", size, color).save(stream, format=fmt)
    return stream.getvalue()


@pytest.mark.parametrize("fmt", ["PNG", "JPEG", "GIF"])
def test_symbols_decode_and_fit_image(fmt):
    lines = image_to_symbols(make_image(fmt), 5, 10)
    assert len(lines) <= 5
    assert all(len(line) <= 10 for line in lines)
    assert any("@" in line for line in lines)


def test_symbols_reject_invalid_or_oversized_images(monkeypatch):
    with pytest.raises(ValueError, match="decode"):
        image_to_symbols(PNG, 5, 10)
    monkeypatch.setattr("epy_reader.terminal_image.MAX_IMAGE_PIXELS", 100)
    with pytest.raises(ValueError, match="dimensions"):
        image_to_symbols(make_image("PNG", (11, 10)), 5, 10)
    with pytest.raises(ValueError, match="dimensions"):
        image_to_symbols(make_image("PNG"), 0, 10)


def test_toggle_symbol_preview_on_and_off():
    reader = object.__new__(Reader)
    reader.symbol_image_preview = False
    reader.keymap = SimpleNamespace(ToggleSymbolImage=(Key("O"),))
    reader.show_win_error = Mock(return_value=NoUpdate())
    reader.toggle_symbol_image()
    assert reader.symbol_image_preview
    reader.toggle_symbol_image()
    assert not reader.symbol_image_preview
    assert "disabled" in reader.show_win_error.call_args.args[1]


def test_symbol_preview_takes_priority_and_restores_screen(monkeypatch):
    reader = object.__new__(Reader)
    reader.setting = SimpleNamespace(InlineImagePreview=True)
    reader.symbol_image_preview = True
    reader.screen = Mock()
    reader.screen.getmaxyx.return_value = (12, 20)
    board = Mock()
    monkeypatch.setattr(Reader, "image_viewer", property(lambda _: pytest.fail("external viewer")))
    assert isinstance(reader.open_image(board, "cover.png", make_image("PNG")), NoUpdate)
    assert any("@" in call.args[2] for call in reader.screen.addnstr.call_args_list)
    assert reader.screen.clear.call_count == 2
    board.getch.assert_called_once()


def test_symbol_preview_forwards_resize():
    reader = object.__new__(Reader)
    reader.symbol_image_preview = True
    reader.screen = Mock()
    reader.screen.getmaxyx.return_value = (12, 20)
    board = Mock()
    board.getch.return_value = Key(curses.KEY_RESIZE)
    assert reader.open_image(board, "cover.png", make_image("PNG")) == Key(curses.KEY_RESIZE)
    assert reader.screen.clear.call_count == 2
