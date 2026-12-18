import base64
import os
import xml.etree.ElementTree as ET
from typing import List, Optional, Tuple, Union

from epy_reader.ebooks import Ebook
from epy_reader.ebooks.base import MAX_BOOK_FILE_BYTES, MAX_IMAGE_BYTES
from epy_reader.models import BookMetadata, TocEntry


class FictionBook(Ebook):
    NAMESPACE = {"FB2": "http://www.gribuser.ru/xml/fictionbook/2.0"}

    def __init__(self, filefb: str):
        self.path = os.path.abspath(filefb)
        if os.path.getsize(self.path) > MAX_BOOK_FILE_BYTES:
            raise ValueError("FB2 exceeds the input file size limit.")
        self.file = filefb

        # populate these attribute
        # by calling self.initialize()

    def get_meta(self) -> BookMetadata:
        title_elem = self.root.find(".//FB2:book-title", FictionBook.NAMESPACE)
        first_name_elem = self.root.find(".//FB2:first-name", FictionBook.NAMESPACE)
        last_name_elem = self.root.find(".//FB2:last-name", FictionBook.NAMESPACE)
        date_elem = self.root.find(".//FB2:date", FictionBook.NAMESPACE)
        identifier_elem = self.root.find(".//FB2:id", FictionBook.NAMESPACE)

        author = first_name_elem.text if first_name_elem is not None else None
        if last_name_elem is not None:
            if author is not None and author != "":
                author += f" {last_name_elem.text}"
            else:
                author = last_name_elem.text

        return BookMetadata(
            title=title_elem.text if title_elem is not None else None,
            creator=author,
            date=date_elem.text if date_elem is not None else None,
            identifier=identifier_elem.text if identifier_elem is not None else None,
        )

    def initialize(self) -> None:
        cont = ET.parse(self.file)
        self.root = cont.getroot()

        self.contents = tuple(self.root.findall("FB2:body/*", FictionBook.NAMESPACE))

        # TODO
        toc_entries: List[TocEntry] = []
        for n, i in enumerate(self.contents):
            title = i.find("FB2:title", FictionBook.NAMESPACE)
            if title is not None:
                toc_entries.append(
                    TocEntry(label="".join(title.itertext()), content_index=n, section=None)
                )
        self.toc_entries = tuple(toc_entries)

    def get_raw_text(self, node: Union[str, ET.Element]) -> str:
        assert isinstance(node, ET.Element)
        ET.register_namespace("", "http://www.gribuser.ru/xml/fictionbook/2.0")
        # sys.exit(ET.tostring(node, encoding="utf8", method="html").decode("utf-8").replace("ns1:",""))
        return ET.tostring(node, encoding="utf8", method="html").decode("utf-8").replace("ns1:", "")

    def get_img_bytestr(self, imgid: str) -> Tuple[str, bytes]:
        # TODO: test if image works
        imgid = imgid.replace("#", "")
        img_elem = next((item for item in self.root if item.get("id") == imgid), None)
        assert img_elem is not None
        imgtype = img_elem.get("content-type")
        img_elem_text = img_elem.text
        assert imgtype is not None
        assert img_elem_text is not None
        max_encoded_chars = 4 * ((MAX_IMAGE_BYTES + 2) // 3)
        if len(img_elem_text) > max_encoded_chars * 2:
            raise ValueError("FB2 image exceeds the size limit.")
        encoded_image = "".join(char for char in img_elem_text if not char.isspace())
        if len(encoded_image) > max_encoded_chars:
            raise ValueError("FB2 image exceeds the size limit.")
        image_bytes = base64.b64decode(encoded_image, validate=True)
        if len(image_bytes) > MAX_IMAGE_BYTES:
            raise ValueError("FB2 image exceeds the size limit.")
        return imgid + "." + imgtype.split("/")[1], image_bytes

    def get_cover(self) -> Optional[Tuple[str, bytes]]:
        image = self.root.find(
            "FB2:description/FB2:title-info/FB2:coverpage/FB2:image",
            FictionBook.NAMESPACE,
        )
        if image is None:
            return None
        href = image.get("{http://www.w3.org/1999/xlink}href", "")
        if not href.startswith("#") or len(href) == 1:
            return None
        if not any(item.get("id") == href[1:] for item in self.root):
            return None
        return self.get_img_bytestr(href)

    def cleanup(self) -> None:
        return
