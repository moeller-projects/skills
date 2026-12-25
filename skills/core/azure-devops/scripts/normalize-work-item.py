#!/usr/bin/env python3
"""normalize-work-item.py
Purpose: Normalize a raw Azure DevOps work item payload into the shared work-item contract shape.
Inputs: Raw Azure DevOps work item JSON on stdin.
Outputs: Normalized work item JSON on stdout.
Side effects: None.
Requires Python 3.9+, standard library only. Run with: python scripts/normalize-work-item.py
"""
from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import _ado_lib as lib


class TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.links: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "a":
            self.links.append(attributes.get("href") or "")
        elif tag == "img":
            alt = attributes.get("alt") or "image"
            src = attributes.get("src") or ""
            self.parts.append(f"![{alt}]({src})")
        elif tag == "br":
            self.parts.append("\n")
        elif tag == "li":
            self.parts.append("\n- ")

    def handle_endtag(self, tag: str) -> None:
        if tag == "a" and self.links:
            target = self.links.pop()
            if target:
                self.parts.append(f" ({target})")
        elif tag in {"th", "td"}:
            self.parts.append("\t")
        elif tag in {"p", "div", "ul", "ol", "li", "tr"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def normalize_html(value: str) -> str:
    if not value:
        return ""
    parser = TextExtractor()
    parser.feed(value)
    parser.close()
    text = "".join(parser.parts)
    text = re.sub(r"\r\n?", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return lib.redact_text(text.strip()) or ""


_HTML_FIELD_NAMES = {
    "System.Description",
    "Microsoft.VSTS.Common.AcceptanceCriteria",
    "Custom.AcceptanceCriteria",
    "Microsoft.VSTS.TCM.ReproSteps",
    "Custom.ReproSteps",
    "Microsoft.VSTS.TCM.SystemInfo",
    "Custom.SystemInfo",
}


# HTMLParser accepts arbitrary element names, including the type arguments in
# Task<Result<Order>>. Even <A> and <Span> may be type arguments. For unmarked
# text look for a closing rich-text tag or an element that needs no closing tag.
_HTML_MARKUP = re.compile(
    r"</(?:p|div|a|span|b|i|u|s|strong|em|del|ins|sub|sup|font|strike|"
    r"h[1-6]|pre|code|blockquote|ul|ol|li|table|thead|tbody|tfoot|tr|th|td)\s*>"
    r"|<(?:br|hr|img)(?:\s+[^<>]*)?/?>", re.IGNORECASE,
)


def normalize_text(value: str, field_format: object) -> str:
    fmt = str(field_format or "").strip().casefold()
    if fmt == "html":
        return normalize_html(value)
    if not fmt and _HTML_MARKUP.search(value or ""):
        # A link or line break can coexist with unescaped generic types.
        tags = {tag.casefold() for tag in re.findall(r"</(\w+)\s*>", value)}
        tags.update(("br", "hr", "img"))

        def preserve_type(match):
            return "<" if match.group(1).casefold() in tags else "&lt;"

        return normalize_html(re.sub(r"(?<=\w)<(?=(\w+)[<,>])", preserve_type, value))
    return lib.redact_text(value) or ""


def normalize_history_value(value: object, field_name: str, field_format=None) -> object:
    if isinstance(value, str):
        if field_name in _HTML_FIELD_NAMES:
            return normalize_text(value, field_format)
        return lib.redact_text(value) or ""
    if isinstance(value, list):
        return [normalize_history_value(item, field_name, field_format) for item in value]
    if isinstance(value, dict):
        return {
            key: normalize_history_value(item, field_name, field_format)
            for key, item in value.items()
        }
    return value


def normalize_identifier(value: object) -> int | None:
    if isinstance(value, int):
        return value
    if isinstance(value, str) and value.isdigit():
        return int(value)
    return None


def normalize_history(updates: object, formats: dict) -> list[dict]:
    if not isinstance(updates, list):
        return []
    history = []
    for update in updates:
        if not isinstance(update, dict):
            continue
        changed_fields = []
        fields = update.get("fields")
        if isinstance(fields, dict):
            for reference_name, values in fields.items():
                if not isinstance(values, dict):
                    continue
                change = {"reference_name": reference_name}
                for source_name, output_name in (("oldValue", "old_value"), ("newValue", "new_value")):
                    if source_name in values:
                        fmt = (update.get("multilineFieldsFormat") or {}).get(reference_name, formats.get(reference_name))
                        if isinstance(fmt, dict):
                            fmt = fmt.get(source_name)
                        change[output_name] = normalize_history_value(values[source_name], reference_name, fmt)
                changed_fields.append(change)
        revised_by = update.get("revisedBy")
        if isinstance(revised_by, dict):
            revised_by = revised_by.get("displayName") or revised_by.get("name")
        history.append({
            "update_id": normalize_identifier(update.get("id")),
            "revision": normalize_identifier(update.get("rev")),
            "revised_by": lib.redact_text(revised_by) if isinstance(revised_by, str) else None,
            "revised_date": update.get("revisedDate"),
            "changed_fields": changed_fields,
        })
    return history


def normalize_relations(relations: object, *, related: bool) -> list[dict]:
    """Return the "Related" links, or every other relation (parent, predecessor, attachment, commit)."""
    if not isinstance(relations, list):
        return []
    normalized = []
    for relation in relations:
        if not isinstance(relation, dict) or not isinstance(relation.get("rel"), str):
            continue
        if (relation["rel"] == "System.LinkTypes.Related") != related:
            continue
        normalized.append({
            "rel": relation["rel"],
            "url": lib.redact_text(relation.get("url")) if isinstance(relation.get("url"), str) else None,
            "attributes": normalize_history_value(relation.get("attributes"), "")
            if isinstance(relation.get("attributes"), dict)
            else {},
        })
    return normalized


def main() -> None:
    if "--help" in sys.argv[1:]:
        print("usage: normalize-work-item.py < work-item.json")
        return
    payload = json.load(sys.stdin)
    fields = payload.get("fields", {})
    work_item_type = fields.get("System.WorkItemType", "")

    def get_field(*names: str) -> str:
        for name in names:
            value = fields.get(name)
            if value is not None:
                return str(value)
        return ""

    formats = payload.get("multilineFieldsFormat") or {}

    def rich_field(*names: str) -> str:
        for name in names:
            value = normalize_text(get_field(name), formats.get(name))
            if value.strip():
                return value
        return ""

    repro = ""
    system_info = ""
    if work_item_type == "Bug":
        repro = rich_field("Microsoft.VSTS.TCM.ReproSteps", "Custom.ReproSteps")
        system_info = rich_field("Microsoft.VSTS.TCM.SystemInfo", "Custom.SystemInfo")

    work_item_id = payload.get("id")
    if isinstance(work_item_id, str) and work_item_id.isdigit():
        work_item_id = int(work_item_id)
    elif not isinstance(work_item_id, int):
        work_item_id = None

    acceptance = rich_field("Microsoft.VSTS.Common.AcceptanceCriteria", "Custom.AcceptanceCriteria")
    # Teams rename or add fields, so criteria can stand under any custom name.
    custom = {name: rich_field(name) for name, value in fields.items()
              if isinstance(value, str) and not name.startswith(("System.", "Microsoft.", "WEF_"))}

    revision = payload.get("rev")
    normalized = {
        "id": work_item_id,
        "revision": revision if isinstance(revision, int) and not isinstance(revision, bool) else None,
        "type": work_item_type,
        "title": lib.redact_text(get_field("System.Title")) or "",
        "description": rich_field("System.Description") or repro,
        "acceptance_criteria": acceptance,
        "repro_steps": repro,
        "system_info": system_info,
        "custom_fields": {name: text for name, text in custom.items() if text and text not in (acceptance, repro, system_info)},
        "tags": lib.redact_text(get_field("System.Tags")) or "",
        "state": lib.redact_text(get_field("System.State")) or "",
        "comments": [
            {
                "id": comment.get("id"),
                "author": lib.redact_text(
                    ((comment.get("createdBy") or {}).get("displayName", ""))
                    if isinstance(comment.get("createdBy") or {}, dict)
                    else ""
                ) or "",
                "content": normalize_text(comment.get("text", ""), comment.get("format")),
                "created_date": comment.get("createdDate"),
                "modified_date": comment.get("modifiedDate"),
            }
            for comment in payload.get("comments", [])
            if isinstance(comment, dict)
        ],
        "history": normalize_history(payload.get("updates"), formats),
        "related_work": normalize_relations(payload.get("relations"), related=True),
        "links": normalize_relations(payload.get("relations"), related=False),
    }
    json.dump(normalized, sys.stdout, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
