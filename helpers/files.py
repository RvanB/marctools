from pathlib import Path

def find_marc_files(path):
    def is_marc_file(path):
        return path.is_file() and path.suffix.lower() in [".marc", ".mrc"]
    
    path = Path(path)
    marc_files = []
    
    if is_marc_file(path):
        return [path]

    elif path.is_dir():
        items = sorted(path.iterdir())
        for item in items:
            if item.is_dir():
                marc_files.extend(find_marc_files(item))
            if is_marc_file(item):
                marc_files.append(item)
    
    return marc_files
