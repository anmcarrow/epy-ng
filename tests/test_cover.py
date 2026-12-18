import base64
import json
import os
import zipfile
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import epy_reader.ebooks.epub as epub_module
import epy_reader.ebooks.fictionbook as fictionbook_module
from epy_reader.config import Config
from epy_reader.ebooks.azw import Azw
from epy_reader.ebooks.epub import Epub
from epy_reader.ebooks.fictionbook import FictionBook
from epy_reader.ebooks.mobi import Mobi
from epy_reader.models import Key
from epy_reader.reader import Reader


def opf(manifest, metadata=""):
    return (
        '<package xmlns="http://www.idpf.org/2007/opf">'
        f"<metadata>{metadata}</metadata><manifest>{manifest}</manifest></package>"
    )


def epub_with_cover(tmp_path, package, images=None, cls=Epub):
    path = tmp_path / "book.epub"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("OPS/book.opf", package)
        for name, data in (images or {}).items():
            archive.writestr(name, data)
    if cls is Epub:
        ebook = Epub(str(path))
    else:
        ebook = object.__new__(cls)
        ebook.file = zipfile.ZipFile(path)
    ebook.root_filepath = "OPS/book.opf"
    ebook.root_dirpath = "OPS/"
    return ebook


@pytest.mark.parametrize("cls", [Epub, Azw])
def test_epub3_cover_property_uses_archive_and_decodes_href(tmp_path, cls):
    package = opf(
        '<item id="c" properties="nav cover-image" href="cover%20art.png" '
        'media-type="image/png"/>'
    )
    ebook = epub_with_cover(tmp_path, package, {"OPS/cover art.png": b"image"}, cls)
    try:
        assert ebook.get_cover() == ("OPS/cover art.png", b"image")
    finally:
        ebook.file.close()


def test_epub2_cover_and_missing_cover(tmp_path):
    package = opf(
        '<item id="image" href="cover.jpg" media-type="image/jpeg"/>',
        '<meta name="cover" content="image"/>',
    )
    ebook = epub_with_cover(tmp_path, package, {"OPS/cover.jpg": b"cover"})
    try:
        assert ebook.get_cover() == ("OPS/cover.jpg", b"cover")
    finally:
        ebook.cleanup()
    empty = epub_with_cover(tmp_path, opf(""))
    try:
        assert empty.get_cover() is None
    finally:
        empty.cleanup()


def test_cover_is_available_after_initializing_epub(tmp_path):
    path = tmp_path / "book.epub"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(
            "META-INF/container.xml",
            '<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
            '<rootfiles><rootfile full-path="OPS/book.opf"/></rootfiles></container>',
        )
        archive.writestr(
            "OPS/book.opf",
            '<package xmlns="http://www.idpf.org/2007/opf" version="3.0">'
            "<metadata/><manifest>"
            '<item id="nav" href="nav.xhtml" properties="nav" media-type="application/xhtml+xml"/>'
            '<item id="chapter" href="chapter.xhtml" media-type="application/xhtml+xml"/>'
            '<item id="cover" href="cover.png" properties="cover-image" media-type="image/png"/>'
            '</manifest><spine><itemref idref="chapter"/></spine></package>',
        )
        archive.writestr(
            "OPS/nav.xhtml",
            '<html xmlns="http://www.w3.org/1999/xhtml" '
            'xmlns:epub="http://www.idpf.org/2007/ops"><body>'
            '<nav epub:type="toc"><a href="chapter.xhtml">Chapter</a></nav></body></html>',
        )
        archive.writestr("OPS/chapter.xhtml", "<p>text</p>")
        archive.writestr("OPS/cover.png", b"cover")
    ebook = Epub(str(path))
    try:
        ebook.initialize()
        assert ebook.get_cover() == ("OPS/cover.png", b"cover")
    finally:
        ebook.cleanup()


@pytest.mark.parametrize("href", ["../outside.png", "%2e%2e/outside.png", "https://x/a.png"])
def test_epub_rejects_unsafe_cover_paths(tmp_path, href):
    package = opf(f'<item properties="cover-image" href="{href}" media-type="image/png"/>')
    ebook = epub_with_cover(tmp_path, package)
    try:
        with pytest.raises(ValueError, match="Unsafe cover"):
            ebook.get_cover()
    finally:
        ebook.cleanup()


def test_epub_cover_respects_image_size_limit(tmp_path, monkeypatch):
    package = opf('<item properties="cover-image" href="c.png" media-type="image/png"/>')
    ebook = epub_with_cover(tmp_path, package, {"OPS/c.png": b"image"})
    monkeypatch.setattr(epub_module, "MAX_IMAGE_BYTES", 2)
    try:
        with pytest.raises(ValueError, match="size limit"):
            ebook.get_cover()
    finally:
        ebook.cleanup()


def test_mobi_cover_uses_contained_converted_file(tmp_path):
    root = tmp_path / "mobi7"
    root.mkdir()
    (root / "content.opf").write_text(
        opf(
            '<item id="c" href="cover.jpg" media-type="image/jpeg"/>',
            '<meta name="cover" content="c"/>',
        )
    )
    (root / "cover.jpg").write_bytes(b"cover")
    ebook = object.__new__(Mobi)
    ebook.root_dirpath = str(root)
    assert ebook.get_cover() == ("cover.jpg", b"cover")


def test_mobi_cover_rejects_symlink_outside_converted_directory(tmp_path):
    root = tmp_path / "mobi7"
    root.mkdir()
    (root / "content.opf").write_text(
        opf('<item properties="cover-image" href="cover.jpg" media-type="image/jpeg"/>')
    )
    outside = tmp_path / "outside.jpg"
    outside.write_bytes(b"cover")
    (root / "cover.jpg").symlink_to(outside)
    ebook = object.__new__(Mobi)
    ebook.root_dirpath = str(root)
    with pytest.raises(ValueError, match="outside"):
        ebook.get_cover()


def test_fb2_cover_and_size_limit(tmp_path, monkeypatch):
    path = tmp_path / "book.fb2"
    encoded = base64.b64encode(b"cover").decode()
    path.write_text(
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" '
        'xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><coverpage><image l:href="#cover"/>'
        "</coverpage></title-info></description><body/>"
        f'<binary id="cover" content-type="image/jpeg">{encoded}</binary></FictionBook>'
    )
    ebook = FictionBook(str(path))
    ebook.initialize()
    assert ebook.get_cover() == ("cover.jpeg", b"cover")
    monkeypatch.setattr(fictionbook_module, "MAX_IMAGE_BYTES", 2)
    with pytest.raises(ValueError, match="size limit"):
        ebook.get_cover()


def test_fb2_without_cover_returns_none(tmp_path):
    path = tmp_path / "book.fb2"
    path.write_text(
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0">'
        "<description><title-info/></description><body/></FictionBook>"
    )
    ebook = FictionBook(str(path))
    ebook.initialize()
    assert ebook.get_cover() is None


def test_existing_config_gains_cover_key_without_losing_custom_bindings(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    directory = tmp_path / ".epy"
    directory.mkdir()
    (directory / "configuration.json").write_text(
        json.dumps({"Setting": {}, "Keymap": {"OpenImage": "i"}})
    )
    config = Config()
    assert config.keymap.OpenCover == (Key("C"),)
    assert config.keymap.ToggleSymbolImage == (Key("O"),)
    assert config.keymap.OpenImage == (Key("i"),)
    assert config.setting.InlineImagePreview is True


def test_existing_config_can_disable_inline_preview(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    directory = tmp_path / ".epy"
    directory.mkdir()
    (directory / "configuration.json").write_text(
        json.dumps({"Setting": {"InlineImagePreview": False}, "Keymap": {}})
    )
    assert Config().setting.InlineImagePreview is False


def test_existing_custom_key_conflict_does_not_override_old_mapping(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    directory = tmp_path / ".epy"
    directory.mkdir()
    (directory / "configuration.json").write_text(
        json.dumps({"Setting": {}, "Keymap": {"AddBookmark": "O"}})
    )
    config = Config()
    assert config.keymap.AddBookmark == (Key("O"),)
    assert config.keymap.OpenCover == (Key("C"),)
    assert config.keymap.ToggleSymbolImage == ()


def test_explicit_cover_binding_preserves_old_mapping_without_toggle_conflict(
    tmp_path, monkeypatch
):
    monkeypatch.setenv("HOME", str(tmp_path))
    directory = tmp_path / ".epy"
    directory.mkdir()
    (directory / "configuration.json").write_text(
        json.dumps({"Setting": {}, "Keymap": {"OpenCover": "O"}})
    )
    config = Config()
    assert config.keymap.OpenCover == (Key("O"),)
    assert config.keymap.ToggleSymbolImage == ()


def test_open_cover_uses_existing_image_viewer():
    reader = object.__new__(Reader)
    reader.ebook = Mock()
    reader.ebook.get_cover.return_value = ("cover.png", b"image")
    reader.open_image = Mock(return_value=Key("q"))
    board = object()

    assert reader.open_cover(board) == Key("q")
    reader.open_image.assert_called_once_with(board, "cover.png", b"image")


def test_open_cover_passes_image_to_viewer_and_cleans_up(tmp_path, monkeypatch):
    path = tmp_path / "book.fb2"
    path.write_text(
        '<FictionBook xmlns="http://www.gribuser.ru/xml/fictionbook/2.0" '
        'xmlns:l="http://www.w3.org/1999/xlink">'
        '<description><title-info><coverpage><image l:href="#cover"/>'
        '</coverpage></title-info></description><body/><binary id="cover" '
        'content-type="image/png">aW1hZ2U=</binary></FictionBook>'
    )
    ebook = FictionBook(str(path))
    ebook.initialize()
    reader = object.__new__(Reader)
    reader.ebook = ebook
    reader.setting = SimpleNamespace(InlineImagePreview=False)
    reader.symbol_image_preview = False
    monkeypatch.setattr(Reader, "image_viewer", property(lambda _: "viewer --flag"))
    seen = []

    def fake_call(args, **kwargs):
        assert args[:2] == ["viewer", "--flag"]
        with open(args[2], "rb") as image:
            assert image.read() == b"image"
        seen.append(args[2])

    monkeypatch.setattr("epy_reader.reader.subprocess.call", fake_call)
    board = Mock()
    board.getch.return_value = Key("q")
    assert reader.open_cover(board) == Key("q")
    assert len(seen) == 1
    assert not os.path.exists(seen[0])


@pytest.mark.parametrize("failure", [None, ValueError("invalid cover")])
def test_open_cover_reports_missing_or_invalid_cover(failure):
    reader = object.__new__(Reader)
    reader.ebook = Mock()
    reader.ebook.get_cover.return_value = None
    reader.ebook.get_cover.side_effect = failure
    reader.open_image = Mock()
    reader.show_win_error = Mock(return_value=Key("q"))

    assert reader.open_cover(object()) == Key("q")
    reader.open_image.assert_not_called()
    reader.show_win_error.assert_called_once()
