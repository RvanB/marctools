# Extract fields from one or more MARC files (binary only)

import argparse
import fastmarc
from pandas import DataFrame
from helpers.files import find_marc_files

def parse_args():
    parser = argparse.ArgumentParser(description='Extract fields from MARC files')

    parser.add_argument("input", help="Input MARC file(s) or directory containing MARC files")
    parser.add_argument("field", help="Field to extract from every MARC record")
    parser.add_argument("output", help="Output file to write extracted fields")

    args = parser.parse_args()
    return args

            
def main():
    args = parse_args()

    input = args.input
    output = args.output
    fieldspec = args.field

    files_flat = find_marc_files(input)

    file_values = {"filename": [], "index": [], "values": []}

    for file in files_flat:
        with open(file, "rb") as f:
            reader = fastmarc.MARCReader(f).build_index()
            values = reader.get_all_values(fieldspec)

            for i, field_contents in enumerate(values):
                for value in field_contents:
                    file_values["filename"].append(file)
                    file_values["index"].append(i)
                    file_values["value"].append(value)

    df = DataFrame.from_dict(file_values)
    df.to_csv(output)

if __name__ == "__main__":
    main();




