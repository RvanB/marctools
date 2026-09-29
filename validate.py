import argparse
import bisect
import re
from io import StringIO
from pathlib import Path
from xml.sax import SAXParseException

import pymarc


parser = argparse.ArgumentParser(description="Validate records in MARC XML file")
parser.add_argument("input_file", help="Input MARC XML file")
args = parser.parse_args()

source = Path(args.input_file).read_text(encoding="utf-8")
lines = source.splitlines(keepends=True)
line_starts = [0]
for line in lines:
    line_starts.append(line_starts[-1] + len(line))


def position(offset):
    line = bisect.bisect_right(line_starts, offset) - 1
    return line + 1, offset - line_starts[line] + 1


def report(message, focus):
    line, column = position(focus)
    print(f"Error: {args.input_file}:{line}:{column}: {message}")
    if lines:
        first_line = max(1, min(line - 4, len(lines) - 8))
        last_line = min(len(lines), first_line + 8)
        for number in range(first_line, last_line + 1):
            marker = ">" if number == line else " "
            content = lines[number - 1].rstrip("\r\n")
            prefix = f"{marker}{number}: "
            print(f"{prefix}{content}")
            if number == line:
                padding = " " * len((prefix + content[:column - 1]).expandtabs(8))
                print(f"{padding}\033[31m^\033[0m")
    if line > len(lines):
        prefix = f">{line}: "
        print(f"{prefix}<end of file>")
        print(f"{' ' * len(prefix)}\033[31m^\033[0m")
    print()


total = 0
valid = 0
namespace_declarations = {}


namespace_pattern = re.compile(
    r'''\b(?P<name>xmlns(?::[A-Za-z_][\w.-]*)?)\s*=\s*(?P<quote>["'])(?P<uri>.*?)(?P=quote)'''
)


def collect_namespaces(text):
    for match in namespace_pattern.finditer(text):
        namespace_declarations[match.group("name")] = match.group()


def validate_record(start, end):
    global total, valid
    total += 1
    # The wrapper is only for pymarc. Locations use the source file.
    record = source[start:end]
    declarations = " ".join(namespace_declarations.values())
    wrapper = f"<collection {declarations}>" if declarations else "<collection>"
    collection = wrapper + "\n" + record + "\n</collection>"
    try:
        records = pymarc.parse_xml_to_array(StringIO(collection))
        if len(records) != 1:
            raise ValueError(f"expected one record, found {len(records)}")
        valid += 1
    except SAXParseException as exc:
        fragment_line = exc.getLineNumber()
        fragment_column = exc.getColumnNumber()
        record_line, record_column = position(start)
        file_line = record_line + fragment_line - 2
        if 1 <= file_line <= len(lines):
            file_column = fragment_column + (record_column - 1 if fragment_line == 2 else 0)
            focus = line_starts[file_line - 1] + max(0, file_column - 1)
        else:
            focus = start
        report(exc.getMessage(), focus)
    except Exception as exc:
        report(str(exc), start)


tag_pattern = re.compile(
    r"</?(?:[A-Za-z_][\w.-]*:)?(?P<name>record|collection)(?=[\s/>])[^>]*>"
)
record_start = None
orphan_start = None
inside_collection = False
cursor = 0


def collect_orphan(start, end):
    global orphan_start
    if inside_collection and orphan_start is None and source[start:end].strip():
        orphan_start = start + len(source[start:end]) - len(source[start:end].lstrip())


def report_orphan(closing_record=False):
    global orphan_start, total
    if orphan_start is not None:
        message = "missing <record> before </record>" if closing_record else "content outside <record>"
        report(message, orphan_start)
        if closing_record:
            total += 1
        orphan_start = None


for match in tag_pattern.finditer(source):
    tag = match.group()
    closing = tag.startswith("</")
    collection_tag = match.group("name") == "collection"

    if record_start is None:
        collect_orphan(cursor, match.start())

    if collection_tag:
        if closing:
            if record_start is not None:
                total += 1
                report("missing </record> before </collection>", match.start())
                record_start = None
            report_orphan()
            inside_collection = False
            break
        collect_namespaces(source[cursor:match.end()])
        inside_collection = True
    elif closing:
        if record_start is not None:
            validate_record(record_start, match.end())
            record_start = None
        elif orphan_start is not None:
            report_orphan(closing_record=True)
        else:
            total += 1
            report("</record> without <record>", match.start())
    else:
        report_orphan()
        if record_start is not None:
            total += 1
            report("missing </record> before next <record>", match.start())
        if not inside_collection:
            collect_namespaces(source[cursor:match.start()])
        record_start = match.start()

    cursor = match.end()

if inside_collection:
    if record_start is not None:
        total += 1
        report("missing </record> at end of file", len(source))
    else:
        collect_orphan(cursor, len(source))
        report_orphan()

print(f"Total records in {args.input_file}: {total}")
print(f"Valid records in {args.input_file}: {valid}")
