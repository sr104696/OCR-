import os
import re
import uuid
import shutil
import subprocess
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import FileResponse, HTMLResponse, RedirectResponse

APP_DIR = Path(__file__).resolve().parent
BASE_DIR = APP_DIR.parent
INPUT_DIR = BASE_DIR / "input"
OUTPUT_DIR = BASE_DIR / "output"

INPUT_DIR.mkdir(parents=True, exist_ok=True)
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Local OCR Processor", version="1.0")


def _safe_name(name: str) -> str:
    name = name.strip()
    name = re.sub(r"[^A-Za-z0-9._-]+", "_", name)
    if not name:
        name = "file"
    return name[:120]


def _run(cmd_list):
    proc = subprocess.run(cmd_list, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return proc.returncode, proc.stdout


def _ensure_tools_available():
    # We rely on ocrmypdf CLI. It requires system deps: tesseract + ghostscript.
    code, out = _run(["ocrmypdf", "--version"])
    if code != 0:
        raise RuntimeError("ocrmypdf not available. Install requirements and try again. Output: " + out)


def _convert_image_to_pdf(image_path: Path, pdf_path: Path):
    # Prefer img2pdf for faithful, fast conversion.
    try:
        import img2pdf
    except Exception as exc:
        raise RuntimeError("img2pdf not installed: " + str(exc))

    with open(pdf_path, "wb") as f_out:
        f_out.write(img2pdf.convert(str(image_path)))


def _ocr_to_pdf(input_path: Path, output_pdf: Path, lang: str = "eng", deskew: bool = True, force: bool = True):
    # Build ocrmypdf command.
    # --skip-text: keep existing text if already searchable
    # --redo-ocr: re-run OCR if there is text layer (useful if text is bad)
    # --force-ocr: force OCR even if text exists (most consistent)
    cmd = [
        "ocrmypdf",
        "--language", lang,
        "--skip-text",
    ]

    if force:
        cmd.append("--force-ocr")

    if deskew:
        cmd.append("--deskew")

    # Reasonable defaults; users can later tune.
    cmd.extend([
        "--optimize", "2",
        "--output-type", "pdf",
        str(input_path),
        str(output_pdf),
    ])

    code, out = _run(cmd)
    if code != 0:
        raise RuntimeError(out)


@app.get("/", response_class=HTMLResponse)
def home():
    html = """
    <html>
      <head>
        <title>Local OCR Processor</title>
        <style>
          body { font-family: Arial, sans-serif; max-width: 760px; margin: 40px auto; }
          .card { padding: 16px 18px; border: 1px solid #ddd; border-radius: 10px; }
          input, select { padding: 8px; margin: 6px 0; }
          button { padding: 10px 14px; cursor: pointer; }
          .small { color: #555; font-size: 13px; }
        </style>
      </head>
      <body>
        <h2>Upload a file to OCR → Download searchable PDF</h2>
        <div class="card">
          <form action="/ocr" method="post" enctype="multipart/form-data">
            <div>
              <input type="file" name="file" required />
            </div>
            <div>
              <label>Language</label><br/>
              <input name="lang" value="eng" />
              <div class="small">Examples: eng, eng+spa, deu, fra</div>
            </div>
            <div>
              <label>Deskew</label>
              <select name="deskew">
                <option value="true" selected>true</option>
                <option value="false">false</option>
              </select>
            </div>
            <div>
              <button type="submit">Run OCR</button>
            </div>
          </form>
          <p class="small">
            Supported input: PDF, PNG, JPG/JPEG, TIFF. Output: searchable PDF.
          </p>
        </div>
      </body>
    </html>
    """
    return HTMLResponse(html)


@app.post("/ocr")
async def ocr_endpoint(file: UploadFile = File(...), lang: str = "eng", deskew: str = "true"):
    _ensure_tools_available()

    deskew_bool = str(deskew).lower() in ["1", "true", "yes", "y"]

    original_name = _safe_name(file.filename or "upload")
    job_id = uuid.uuid4().hex[:12]

    in_path = INPUT_DIR / (job_id + "__" + original_name)
    with open(in_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    # If image input, convert to a PDF first.
    ext = in_path.suffix.lower()
    pdf_for_ocr = in_path
    tmp_pdf = None

    if ext in [".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"]:
        tmp_pdf = INPUT_DIR / (job_id + "__" + in_path.stem + ".pdf")
        _convert_image_to_pdf(in_path, tmp_pdf)
        pdf_for_ocr = tmp_pdf
    elif ext != ".pdf":
        raise HTTPException(status_code=400, detail="Unsupported file type: " + ext)

    out_pdf = OUTPUT_DIR / (job_id + "__ocr.pdf")

    try:
        _ocr_to_pdf(pdf_for_ocr, out_pdf, lang=lang, deskew=deskew_bool, force=True)
    except Exception as exc:
        raise HTTPException(status_code=500, detail="OCR failed: " + str(exc))

    return RedirectResponse(url="/download/" + out_pdf.name, status_code=303)


@app.get("/download/{filename}")
def download(filename: str):
    path = OUTPUT_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Not found")
    return FileResponse(path, media_type="application/pdf", filename="ocr_output.pdf")
