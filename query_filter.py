# Extract fields from one or more MARC files (binary only)

import argparse
import fastmarc
import pymarc
from pandas import DataFrame
from helpers.files import find_marc_files

def parse_args():
    parser = argparse.ArgumentParser(description='Extract fields from MARC files')

    parser.add_argument("input", help="Input MARC file(s) or directory containing MARC files")
    parser.add_argument("field", help="Field to extract from every MARC record")
    parser.add_argument("query", help="Value to search for in the specified field")
    parser.add_argument("output", help="Output file to write extracted fields")

    args = parser.parse_args()
    return args

            
def main():
    args = parse_args()

    input = args.input
    output = args.output
    fieldspec = args.field
    query = args.query

    files_flat = find_marc_files(input)
    
    output_started = False

    with open(output, "wb") as out_file:
        for file in files_flat:
            with open(file, "rb") as f, fastmarc.MARCReader(f) as reader:
                # One search per file: an index would cost a full pass of its own.
                results = reader.search(fieldspec, query)
                if not results:
                    continue

                values = reader.get_all_values(fieldspec)
                if output_started:
                    print()
                print(f"File: {file}")
                output_started = True

                for i, idx in enumerate(results):
                    record = reader[idx]

                    # Append record to output file as binary marc
                    out_file.write(record.as_marc())

                    record_matches = values[idx]
                    for j, match in enumerate(record_matches):
                        mult_marker = f"({j})" if j > 0 else ""
                        print(f"\t{i}{mult_marker}: {match}")

if __name__ == "__main__":
    main();




