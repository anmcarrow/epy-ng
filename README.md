# `$ epy`

[![Build and tests](https://github.com/anmcarrow/epy-ng/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/anmcarrow/epy-ng/actions/workflows/tests.yml)
[![CodeQL security scan](https://github.com/anmcarrow/epy-ng/actions/workflows/codeql.yml/badge.svg?branch=main)](https://github.com/anmcarrow/epy-ng/actions/workflows/codeql.yml)
[![PyPI version](https://img.shields.io/pypi/v/epy-ng-reader)](https://pypi.org/project/epy-ng-reader/)
[![Python versions](https://img.shields.io/pypi/pyversions/epy-ng-reader)](https://pypi.org/project/epy-ng-reader/)
[![License](https://img.shields.io/pypi/l/epy-ng-reader)](https://pypi.org/project/epy-ng-reader/)
[![PyPI downloads per month](https://img.shields.io/pypi/dm/epy-ng-reader)](https://pypistats.org/packages/epy-ng-reader)

![screenshot](https://raw.githubusercontent.com/wustho/epy/master/screenshot.png)

CLI Ebook Reader.

This is a maintained fork of [epr](https://github.com/wustho/epr) with these extra features:

- Supported formats:
  - Epub (.epub, .epub3)
  - FictionBook (.fb2)
  - Mobi (.mobi)
  - AZW3 (.azw, .azw3)
  - [URL](#url-support)
- Reading progress percentage
- Bookmarks
- External dictionary integration (`sdcv`, `dict` or `wkdict`)
- Inline formats: **bold** and _italic_ (depend on terminal and font capability. Italic only supported in python>=3.7)
- Text-to-Speech (with additional setup, read [below](#text-to-speech))
- [Double Spread](#double-spread)
- Seamless (disabled by default, read [below](#reading-tips-using-epy))

This fork is regularly updated and tested in CI on Linux and macOS.

## Installation

- Via PyPI (Linux and macOS)

  ```shell
  pip3 install epy-ng-reader
  ```

  Do not install it alongside the legacy `epy-reader` distribution; both use the
  `epy_reader` import package. Remove the old distribution first:

  ```shell
  python -m pip uninstall epy-reader
  ```

- Via Pip+Git

  ```shell
  pip3 install git+https://github.com/anmcarrow/epy-ng.git
  ```

- Windows Binary

  Standalone binary for Windows is available at the [release page](https://github.com/anmcarrow/epy-ng/releases).

## Install and run from source

Requires Python 3.8 or later and Poetry. From the repository root, install the project
and its development dependencies with Poetry:

```shell
poetry install
poetry run epy "/path/to/your book.epub"
```

Run the test suite and build the source distribution and wheel with:

```shell
poetry run pytest -vv
poetry build
```

To install the checked-out source into the active Python environment with pip instead:

```shell
python -m pip install .
epy "/path/to/your book.epub"
```

The PyPI distribution is named `epy-ng-reader`; the installed command remains `epy`.

## Usage
- `epy /path/to/your/book/book.epub` (quote the path if it contains spaces)
- **c** Switching the color profile
- **Shift + h** Previous chapter
- **Shift + l** Next chapter
- **Shift + g** Skip to the end of the chapter
- **g** Skip to the beginning of the chapter
- **Shift + m** Show metadata of the book
- **t** Table of contents
- **/** Search
- **b** Add bookmark
- **Shift + b** Show bookmarks
- **q** Quit
- **-** Shrink the text
- **+** Enlarge the text
- **o** Open an illustration visible on the current page
- **Shift + c** Open the book cover, if available
- **Shift + o** Toggle symbol-based image previews
- **s** Show or hide progress
- **?** Show the active key bindings

`OpenImage`, `OpenCover` and `ToggleSymbolImage` can be changed in the
configuration file. Existing bindings are preserved: if a new default key is
already assigned, its new action remains unassigned. Check **?** for the active
bindings. **o** opens only illustrations visible on the current page; if there
are several, select one with the scroll keys and press Enter. **Shift + c**
opens the cover when available in EPUB, FB2, MOBI and AZW books.

Symbol preview is off at startup. To use it, press **Shift + o**, close the
confirmation with **q**, then press **Shift + c** for the cover or **o** for an
illustration. Press any key to close the preview; press **Shift + o** again to
disable the mode. It displays PNG, JPEG and GIF images as approximate
monochrome characters, not pixel graphics, and resets when a book is reopened.

PNG, JPEG and GIF images can be previewed in iTerm2 with **o** for an
illustration and **Shift + c** for the cover. Set `"InlineImagePreview": false`
in the `Setting` section of the configuration file to disable the iTerm2
preview. It is not supported inside tmux or screen; when symbol preview is off,
other terminals and formats use the configured external viewer. Zed's
integrated terminal does not support the required graphics protocols; use
symbol preview there if preferred. Images are not yet displayed automatically
among the book's text.

## Color profiles
In the config file you will see the following section.
   ```
    "DarkColorFG": 47,
    "DarkColorBG": 235,
    "LightColorFG": 238,
    "LightColorBG": 253,
   ```

Change the values by using this image. (Make sure to ignore zeros at the beginning, it won't launch otherwise.)
![image](https://user-images.githubusercontent.com/108401269/198876974-c8420de1-b256-42fd-9a09-3a69c5019608.png)

## Reading Tips Using Epy

When reading using `epy` you might occasionally find triple asteriks `***`.
That means you reach the end of some section in your ebook
and the next line (right after those three asteriks, which is in new section)
will start at the top of the page.
This might be disorienting, so the best way to get seamless reading experience
is by using next-page control (`space`, `l` or `Right`)
instead of next-line control (`j` or `Down`).

If you really want to get seamless reading experience, you can set `SeamlessBetweenChapters`
to `true` in configuration file. But it has its drawback with more memory usage, that's why
it's disabled by default.

## Configuration File

Config file is available in json format which is located at:

- Linux and macOS: `~/.config/epy/configuration.json` or `~/.epy/configuration.json`
- Windows: `%USERPROFILE%\.epy\configuration.json`

## URL Support

You can read online books like: short stories, fan fiction, etc. using `epy` with an url as cli argument.
Pretty useful when you want to read with less distraction.
`epy` will also remember your reading progress online.

HTTP and HTTPS URLs are accepted, including localhost and private-LAN addresses; plain HTTP is useful for local devices and services. Redirects may use either scheme. Network reads have timeouts and HTML/image responses have size limits. URL requests honor the standard proxy environment variables (`HTTP_PROXY`, `HTTPS_PROXY`, `ALL_PROXY`, and `NO_PROXY`).

eg. You can read [Moby Dick from gutenberg](https://www.gutenberg.org/files/2701/2701-h/2701-h.htm)
directly with:

```shell
$ epy https://www.gutenberg.org/files/2701/2701-h/2701-h.htm
```

But note that `epy` will never be a web browser, it's simply a TUI program to read
your favorite fiction stories in the comfort of a terminal.
So please do not expect for web browser features to be implemented in `epy`.

## Using Mouse

Although mouse support is useful when running `epy` on Termux Android, it’s disabled by default
since most people find it intrusive when using `epy` in desktop.
But you can enable it by setting `MouseSupport` to `true` in config file.

| Key | Action |
| --- | --- |
| `Left Click` (right side of screen) | next page |
| `Left Click` (left side of screen) | prev page |
| `Right Click` | ToC |
| `Scroll Up` | scroll up |
| `Scroll Down` | scroll down |
| `Ctrl` + `Scroll Up` | increase text width |
| `Ctrl` + `Scroll Down` | decrease text width |

## Text-to-Speech

To get Text-to-Speech (TTS) support, external TTS engine is necessary.

List of supported engines:

- `mimic`
- `pico2wave`
- `gtts-mpv` (requires both [gTTS](https://pypi.org/project/gTTS) and [MPV](https://www.mpv.io))

The `gtts-mpv` engine sends the text being spoken to Google's text-to-speech service. Do not enable it for books whose contents you do not want sent to an external service.

## Dictionary

To use "Define Word" you will have to install an external dictionary cli program (`sdcv`, `dict` or `wkdict`). After you've done that, it is recommended to manually modify the configuration.json file, and set your desired dictionary there, so everything works properly.

After that you will be able to find definition of word by pressing `d`, and aprompt will appear to let you type in word to define.

## Double Spread

Double spread is intended to mimic the behaviour of real book,
so line scrolling navigation will act as scrolling page and textwidth is not adjustable.

## Changelog

- `v2026.12.18.1`: Added cover extraction for EPUB, FB2, MOBI and AZW; **Shift + c**
  opens the cover and **o** opens a visible illustration. Added PNG/JPEG/GIF
  previews in iTerm2 and an optional monochrome symbol preview toggled with
  **Shift + o**, with external-viewer fallback when appropriate. Added CodeQL
  security scanning and macOS CI coverage, improved parsing performance for
  long lists and indented text, and updated Poetry development dependencies.

- `v2026.12.18`: Renamed the PyPI distribution to `epy-ng-reader`; the installed command remains `epy`.
  Added Python 3.13 compatibility, improved security handling of URLs and ebook files, and added
  resource limits and temporary-file cleanup. The package now includes release artifact checks
  and refuses to load when the legacy `epy-reader` distribution is also installed.

- `v2021.10.23`: Major refactoring which harness a lot of new stuff in `python>=3.7`
  and `epy` won't be backward compatible with older python version and older configuration.

- `v2022.1.8`: Change in configuration and reading states schema that is not backward compatible.
  So if error is encountered, deleting the configuration and states file might fix the issue.

- `v2022.1.15`: Early implementation of URL support, table of contents isn't available for now.

- `v2022.1.23`: Library implementation: ability to switch ebook from reading history
  inside epy (default key: `R`).

- `v2022.2.5`: Fix process.join() issue for unstarted process.

- `v2022.10.2`: Major breakdown `epy.py` module into package structure for easier development.
