import os
import zipfile
from pathlib import Path


def zip_dir(src_dir, zip_path):
    src_dir = Path(src_dir)
    zip_path = Path(zip_path)

    if zip_path.exists():
        zip_path.unlink()

    with zipfile.ZipFile(str(zip_path), 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        for path in src_dir.rglob('*'):
            if path.is_dir():
                continue
            arcname = str(path.relative_to(src_dir))
            zf.write(str(path), arcname)


def main():
    # This script is included mainly to match the spec. In this environment, files already exist.
    # It zips the current project folder into ocr_app.zip
    project_root = Path(__file__).parent
    zip_path = project_root.parent / 'ocr_app.zip'
    zip_dir(project_root, zip_path)
    print(str(zip_path))


if __name__ == '__main__':
    main()
