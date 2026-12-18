"""Interchange formats. All import adapters return uncommitted resume drafts."""
import json
import re
from uuid import uuid4

import yaml
from pydantic import ValidationError

from .design import catalog
from .render import Basics, Content, Entry, Resume, Section, safe_url


class ImportIssue(ValueError):
    pass


def unique(pairs):
    result = {}
    for key, value in pairs:
        if not isinstance(key, str) or key in result:
            raise ImportIssue("Use unique text keys in each object.")
        result[key] = value
    return result


class DocumentLoader(yaml.SafeLoader):
    def construct_mapping(self, node, deep=False):
        return unique(self.construct_pairs(node, deep))


def parse_yaml(source):
    depth = 0
    for event in yaml.parse(source, Loader=DocumentLoader):
        if getattr(event, "anchor", None) or getattr(event, "tag", None):
            raise ImportIssue("YAML anchors, aliases and explicit tags are disabled.")
        if isinstance(event, (yaml.MappingStartEvent, yaml.SequenceStartEvent)):
            depth += 1
        elif isinstance(event, (yaml.MappingEndEvent, yaml.SequenceEndEvent)):
            depth -= 1
        if depth > 32:
            raise ImportIssue("YAML nesting exceeds 32 levels.")
    return yaml.load(source, Loader=DocumentLoader)


def restore(raw, warnings):
    if type(raw.get("schemaVersion")) is not int or raw["schemaVersion"] != 1:
        raise ImportIssue("Unsupported VitaCraft document version. Expected version 1.")
    design = raw.get("presentation", {})
    registered = {font["id"] for font in catalog()}
    for group in [design, design.get("overrides", {}), *design.get("sections", {}).values()]:
        for item in [group, *group.get("roles", {}).values()]:
            for key in ("font", "fallback"):
                face = item.get(key)
                if isinstance(face, str) and re.fullmatch("vc-[a-f0-9]{64}", face) and face not in registered:
                    item[key] = "Liberation Sans"
                    warnings.add("A private font is unavailable. Review the Liberation Sans substitution before saving.")
    return Resume.model_validate(raw)


HEADINGS = {
    "summary": ("summary", "profile", "professional profile", "professional summary", "objective", "about me"),
    "work": ("work", "experience", "employment", "work experience", "professional experience", "employment history"),
    "education": ("education", "academic background", "qualifications"),
    "projects": ("projects", "selected projects", "selected project", "personal projects"),
    "skills": ("skills", "technical skills", "core competencies", "technologies"),
    "custom": ("certificates", "certifications", "awards", "languages", "publications", "interests", "volunteering", "references", "contact"),
}
KINDS = {heading: kind for kind, headings in HEADINGS.items() for heading in headings}


def section(title):
    return Section(id=uuid4().hex, title=title,
                   kind=KINDS.get(title.strip().rstrip(":").casefold(), "custom"))


def draft():
    return Resume(schemaVersion=1, name="Imported resume",
                  content=Content(basics=Basics(name="", label="", contact=""), sections=[]))


def from_markdown(source):
    doc = draft()
    basics = doc.content.basics
    current = entry = None
    for number, raw in enumerate(source.splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("# "):
            if basics.name or current:
                raise ImportIssue(f"Line {number} needs a section heading (##).")
            basics.name = line[2:].strip()
        elif line.startswith("## "):
            current = section(line[3:].strip())
            doc.content.sections.append(current)
            entry = None
        elif line.startswith("### "):
            if not current:
                raise ImportIssue(f"Add a section heading before line {number}.")
            entry = Entry(id=uuid4().hex, title=line[4:].strip())
            current.entries.append(entry)
        elif not current:
            if not basics.label:
                basics.label = line
            else:
                basics.contact = (basics.contact + " " + line).strip()
        elif re.match(r"^[-*+]\s+", line):
            if not entry:
                entry = Entry(id=uuid4().hex, title="")
                current.entries.append(entry)
            entry.highlights.append(line[2:].strip())
        elif entry:
            entry.description = (entry.description + "\n" + line).strip()
        else:
            current.text = (current.text + "\n" + line).strip()
    if not (basics.name or doc.content.sections):
        raise ImportIssue("Use # for the candidate name or ## for a section.")
    return doc


def markdown_text(doc):
    person = doc.content.basics
    lines = ["# " + person.name if person.name else "", person.label, person.contact]
    for block in doc.content.sections:
        if block.hidden:
            continue
        lines.extend(["## " + (block.title or "Custom section"), block.text])
        for entry in block.entries:
            title = " · ".join(filter(None, [entry.title, entry.company]))
            if title:
                lines.append("### " + title)
            lines.extend([" · ".join(filter(None, [entry.dates, entry.location, entry.grade])), entry.description,
                          "\n".join("- " + text for text in entry.highlights)])
    return "\n\n".join(line for line in lines if line) + "\n"


def joined(*values):
    return " · ".join(value for value in values if value)


def location(value):
    if isinstance(value, dict):
        return joined(*(value.get(k) for k in ("address", "city", "region", "postalCode", "countryCode")))
    return value or ""


def report_unmapped(item, known, path, warnings):
    for field in item.keys() - set(known.split()):
        warnings.add(f"Unmapped field: {path}.{field[:80]}")


def from_json_resume(raw, warnings):
    doc = draft()
    basics = raw.get("basics", {})
    report_unmapped(basics, "name label email phone location url profiles summary", "basics", warnings)
    links = [basics.get("url")]
    for profile in basics.get("profiles", []):
        links.append(profile.get("url") or joined(profile.get("network"), profile.get("username")))
    doc.content.basics = Basics(name=basics.get("name", ""), label=basics.get("label", ""),
        contact=joined(basics.get("email"), basics.get("phone"), location(basics.get("location")), *links))
    if basics.get("summary"):
        summary = section("Summary")
        summary.text = basics["summary"]
        doc.content.sections.append(summary)
    groups = {"work":"Experience", "education":"Education", "projects":"Projects", "skills":"Skills",
              "certificates":"Certifications", "awards":"Awards", "publications":"Publications",
              "languages":"Languages", "volunteer":"Volunteering", "interests":"Interests",
              "references":"References"}
    if not set(raw).intersection({"basics", *groups}):
        raise ImportIssue("Expected VitaCraft v1 or JSON Resume fields.")
    for key, title in groups.items():
        if not raw.get(key):
            continue
        block = section(title)
        if not isinstance(raw[key], list):
            raise ImportIssue(f"{key} must be a list.")
        for item in raw[key]:
            report_unmapped(item, "position title language name organization institution issuer publisher awarder "
                            "entity studyType area startDate endDate url summary description reference fluency score "
                            "keywords roles date location highlights courses", key, warnings)
            for field in ("highlights", "keywords", "roles", "courses"):
                values = item.get(field, [])
                if not isinstance(values, list) or not all(isinstance(value, str) for value in values):
                    raise ImportIssue(f"{key}.{field} must be a list of text values.")
            label = item.get("position") or item.get("title") or item.get("language") or item.get("name", "")
            company = joined(*(item.get(k) for k in ("organization","institution","issuer","publisher","awarder","entity")))
            if key == "work":
                company = item.get("name", "") if item.get("position") else company
            if key == "education":
                label = joined(item.get("studyType"), item.get("area"))
            dates = " – ".join(filter(None, [item.get("startDate"), item.get("endDate")]))
            url = item.get("url")
            if url and safe_url(url):
                url = f"[{url}]({url})"
            description = joined(*(item.get(k) for k in ("summary","description","reference","fluency")),
                                 item.get("score") if key != "education" else "",
                                 ", ".join(item.get("keywords", [])), ", ".join(item.get("roles", [])), url)
            block.entries.append(Entry(id=uuid4().hex, title=label, company=company, dates=dates or item.get("date",""),
                                      location=location(item.get("location")), description=description,
                                      grade=item.get("score", "") if key == "education" else "",
                                      highlights=item.get("highlights", []) + item.get("courses", [])))
        doc.content.sections.append(block)
    for key in raw.keys() - set(groups) - {"basics", "$schema"}:
        warnings.add(f"Unmapped top-level field: {key[:80]}")
    warnings.add("Review combined fields and source values. Profile details, images and nonstandard entry fields may be omitted.")
    return doc


def parse(data, kind):
    warnings = set()
    if kind == "pdf":
        from .pdf_import import pdf_draft
        doc, source = pdf_draft(data, warnings)
    else:
        source = data.decode("utf-8-sig")
        if kind == "md":
            doc = from_markdown(source)
            warnings.add("Check heading levels, title, contact lines and bullets. Markdown has no design settings.")
        else:
            raw = parse_yaml(source) if kind == "yaml" else json.loads(source, object_pairs_hook=unique)
            if not isinstance(raw, dict):
                raise ImportIssue("The document must contain one object.")
            if "schemaVersion" in raw or "content" in raw:
                doc = restore(raw, warnings)
            else:
                doc = from_json_resume(raw, warnings)
    # Adapters build lists incrementally. Validate the completed graph, including IDs and limits.
    doc = Resume.model_validate(doc.model_dump())
    if len(doc.model_dump_json(exclude_none=True).encode()) > 256000:
        raise ImportIssue("The mapped resume exceeds the 256 KB document limit.")
    notes = sorted(warnings)
    if len(notes) > 40:
        notes = notes[:40] + ["Additional unmapped fields. Check the original source."]
    return {"document": doc.model_dump(exclude_none=True), "warnings": notes, "source": source}


def import_result(data, kind):
    try:
        return parse(data, kind)
    except ImportIssue as exc:
        return {"error": str(exc)}
    except ValidationError as exc:
        issue = exc.errors()[0]
        return {"error": ".".join(map(str, issue["loc"])) + " — " + issue["msg"]}
    except json.JSONDecodeError as exc:
        return {"error": f"Invalid JSON at line {exc.lineno}, column {exc.colno}."}
    except yaml.MarkedYAMLError as exc:
        line = exc.problem_mark.line + 1 if exc.problem_mark else 1
        return {"error": f"Invalid YAML near line {line}."}
    except (ValueError, AttributeError, KeyError, TypeError, RecursionError, yaml.YAMLError):
        return {"error": "Check the file encoding, document structure and field types."}
