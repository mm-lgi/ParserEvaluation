from docling_core.transforms.serializer.base import BaseTableSerializer, SerializationResult
from docling_core.types.doc import DocItem, DoclingDocument, RichTableCell
from docling_core.transforms.serializer.common import create_ser_result      
from docling_core.transforms.serializer.base import BaseDocSerializer
from docling_core.types.doc import TableItem

from marker.renderers.markdown import MarkdownRenderer

from typing import Any, Union
import html

class PatchedMarkdownRenderer(MarkdownRenderer):
            html_tables_in_markdown = True

class CustomMarkdownTableSerializer(BaseTableSerializer):
    """Custom Markdown-Table serializer to serialize tables as html-tables"""
    def serialize(
        self,
        *,
        item: TableItem,
        doc_serializer: BaseDocSerializer,
        doc: DoclingDocument,
        **kwargs: Any,
    ) -> SerializationResult:
        """Serializes the passed table item to HTML."""
        res_parts: list[SerializationResult] = []
        cap_res = doc_serializer.serialize_captions(item=item, tag="caption", **kwargs)
        if cap_res.text:
            res_parts.append(cap_res)

        if item.self_ref not in doc_serializer.get_excluded_refs(**kwargs):
            body = ""
            span_source: Union[DocItem, list[SerializationResult]] = []

            for i, row in enumerate(item.data.grid):
                body += "<tr>"
                for j, cell in enumerate(row):

                    rowspan, rowstart = (
                        cell.row_span,
                        cell.start_row_offset_idx,
                    )
                    colspan, colstart = (
                        cell.col_span,
                        cell.start_col_offset_idx,
                    )

                    if rowstart != i:
                        continue
                    if colstart != j:
                        continue

                    if isinstance(cell, RichTableCell):
                        ser_res = doc_serializer.serialize(
                            item=cell.ref.resolve(doc=doc), **kwargs
                        )
                        content = ser_res.text
                        span_source = [ser_res]
                    else:
                        content = html.escape(cell.text.strip())
                        span_source = item

                    celltag = "td"
                    if cell.column_header or cell.row_section:
                        celltag = "th"

                    opening_tag = f"{celltag}"
                    if rowspan > 1:
                        opening_tag += f' rowspan="{rowspan}"'
                    if colspan > 1:
                        opening_tag += f' colspan="{colspan}"'

                    text_dir = self.get_text_direction(content)
                    if text_dir == "rtl":
                        opening_tag += f' dir="{text_dir}"'

                    body += f"<{opening_tag}>{content}</{celltag}>"
                body += "</tr>"

            if body:
                body = f"<tbody>{body}</tbody>"
                res_parts.append(create_ser_result(text=body, span_source=span_source))

        text_res = "".join([r.text for r in res_parts])
        text_res = f"<table>{text_res}</table>" if text_res else ""

        return create_ser_result(text=text_res, span_source=res_parts) 

    def get_text_direction(self, text: str) -> str:
        import unicodedata
        """Determine the text direction of a given string as LTR or RTL script."""
        if not text:
            return "ltr" 

        rtl_scripts = {"R", "AL"}
        rtl_chars = sum(unicodedata.bidirectional(c) in rtl_scripts for c in text)

        return (
            "rtl"
            if unicodedata.bidirectional(text[0]) in rtl_scripts
            or rtl_chars > len(text) / 2
            else "ltr"
        )