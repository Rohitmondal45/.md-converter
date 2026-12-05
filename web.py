import io
from pathlib import Path

from flask import Flask, render_template_string, request, send_file
from markitdown import MarkItDown, StreamInfo

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 10 * 1024 * 1024  # 10 MB
ALLOWED = {".pdf", ".docx", ".pptx", ".xlsx", ".xls", ".html", ".csv"}
md = MarkItDown(enable_plugins=False)

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>MD File Converter - PDF, Word, Excel to Markdown</title>
<meta name="description" content="Free online Markdown converter for PDF, Word, PowerPoint, Excel, HTML and CSV files.">
<style>
body{font-family:system-ui,sans-serif;background:#f4f6fb;margin:0;color:#1d2433}
main{max-width:560px;margin:60px auto;padding:32px;background:#fff;border-radius:16px;text-align:center;box-shadow:0 8px 30px #0001}
input{display:block;width:100%;box-sizing:border-box;padding:36px 12px;margin:24px 0;border:2px dashed #7a8cff;border-radius:12px}
button{background:#3b4ee0;color:#fff;border:0;border-radius:8px;padding:14px 32px;font-size:16px;cursor:pointer}
.error{color:#b00020}
small{display:block;margin-top:20px;color:#667}
</style>
</head>
<body>
<main>
<h1>File to Markdown Converter</h1>
<p>Upload a file and download it as .md</p>
{% if error %}<p class="error">{{ error }}</p>{% endif %}
<form method="post" action="/" enctype="multipart/form-data">
<input type="file" name="file" accept="{{ types }}" required>
<button type="submit">Convert to .md</button>
</form>
<small>PDF, Word, PowerPoint, Excel, HTML, CSV. Max 10 MB.</small>
</main>
</body>
</html>"""


def page(error=None, code=200):
    return render_template_string(PAGE, error=error, types=",".join(sorted(ALLOWED))), code


@app.route("/", methods=["GET", "POST"])
def home():
    if request.method != "POST":
        return page()
    f = request.files.get("file")
    if not f or not f.filename:
        return page("Please choose a file.", 400)
    name = Path(f.filename)
    ext = name.suffix.lower()
    if ext not in ALLOWED:
        return page("This file type is not supported.", 400)
    try:
        data = io.BytesIO(f.read())
        text = md.convert_stream(data, stream_info=StreamInfo(extension=ext)).markdown
    except Exception:
        app.logger.exception("Conversion failed")
        return page("Could not convert this file.", 422)
    if not text.strip():
        return page("No text found. Scanned files are not supported.", 422)
    return send_file(io.BytesIO(text.encode("utf-8")), mimetype="text/markdown",
                     as_attachment=True, download_name=name.stem + ".md")


@app.errorhandler(413)
def too_big(_):
    return page("File is larger than 10 MB.", 413)


if __name__ == "__main__":
    app.run(port=5000)
