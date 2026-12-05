import base64
import io
import zipfile
from pathlib import Path

from flask import Flask, render_template_string, request, send_file
from markitdown import MarkItDown, StreamInfo

APP_NAME = "MarkDrop"          # change the website name here
CONTACT = "on45line@gmail.com"
SITE_URL = "https://md-converter-t7ty.onrender.com"  # change if you add a domain
GOOGLE_VERIFY = ""             # paste the Google Search Console code here
MAX_MB = 10
MAX_FILES = 10
ALLOWED = {".pdf", ".docx", ".pptx", ".xlsx", ".xls", ".html", ".csv"}

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = MAX_MB * 1024 * 1024
md = MarkItDown(enable_plugins=False)

LAYOUT = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{{ title }}</title>
{% if path %}<link rel="canonical" href="{{ site }}{{ path }}">{% endif %}
{% if verify %}<meta name="google-site-verification" content="{{ verify }}">{% endif %}
<meta name="description" content="Free online Markdown converter for PDF, Word, PowerPoint, Excel, HTML and CSV files.">
<style>
*{box-sizing:border-box}
body{font-family:system-ui,sans-serif;margin:0;background:#f3f7f6;color:#14302b}
header,footer{padding:18px 24px;text-align:center}
header a{font-size:22px;font-weight:800;color:#0f766e;text-decoration:none}
main{max-width:720px;margin:0 auto;padding:16px;text-align:center}
h1{font-size:clamp(26px,5vw,38px)}
.card{background:#fff;border-radius:18px;padding:24px;box-shadow:0 8px 30px #0001}
#drop{display:block;border:2px dashed #0f766e;border-radius:14px;padding:48px 16px;cursor:pointer}
#drop.over{background:#d9f2ee}
input[type=file]{display:block;margin:16px auto 0;max-width:100%}
ul{list-style:none;padding:0;overflow-wrap:anywhere}
button{background:#0f766e;color:#fff;border:0;border-radius:10px;padding:15px 36px;font-size:17px;cursor:pointer;margin-top:12px}
.error{color:#b00020;overflow-wrap:anywhere}
.btn{display:inline-block;background:#0f766e;color:#fff;text-decoration:none;border-radius:8px;padding:10px 18px}
.row{display:flex;flex-wrap:wrap;gap:12px;justify-content:space-between;align-items:center;padding:12px 0;border-bottom:1px solid #e3ecea;text-align:left}
.row span{min-width:0}
.types{display:flex;flex-wrap:wrap;gap:10px;justify-content:center;margin:24px 0}
.types span{background:#fff;border-radius:10px;padding:10px 16px;box-shadow:0 2px 8px #0001}
.text{text-align:left;line-height:1.6}
footer a{color:#0f766e}
</style>
</head>
<body>
<header><a href="/">{{ name }}</a></header>
<main>{{ body|safe }}</main>
<footer><a href="/privacy">Privacy Policy</a></footer>
</body>
</html>"""

HOME = """<h1>Convert files to Markdown</h1>
<p>Drop your files and download clean .md text.</p>
<div class="card">
{% if error %}<p class="error">{{ error }}</p>{% endif %}
<form method="post" action="/" enctype="multipart/form-data">
<label id="drop"><strong>Drag &amp; drop files here</strong><br>or choose them below
<input id="files" type="file" name="files" accept="{{ types }}" multiple required></label>
<ul id="list"></ul>
<button type="submit">Convert to .md</button>
</form>
<p><small>Up to {{ count }} files, {{ mb }} MB in total. Several files can be downloaded one by one or as a zip.</small></p>
</div>
<div class="types"><span>PDF</span><span>Word</span><span>PowerPoint</span><span>Excel</span><span>HTML</span><span>CSV</span></div>
<div class="card text">
<h2>How to convert a file to Markdown</h2>
<ol><li>Choose or drag your files into the box.</li>
<li>Click <b>Convert to .md</b>.</li>
<li>Download your Markdown file. For several files, download them one by one or as a zip.</li></ol>
<h2>FAQ</h2>
<h3>What is a .md file?</h3>
<p>A Markdown file is plain text with simple marks for headings, lists, links and tables.</p>
<h3>Which files are supported?</h3>
<p>PDF, Word (.docx), PowerPoint (.pptx), Excel (.xlsx, .xls), HTML and CSV.</p>
<h3>Can it read scanned PDFs?</h3>
<p>No. Pages that are only images are not read.</p>
<h3>Will the layout stay the same?</h3>
<p>No. The goal is readable text. Check headings and tables after converting.</p>
<h3>Do I need an account?</h3>
<p>No. See the <a href="/privacy">Privacy Policy</a> for how files are handled.</p>
</div>
<script>
const drop = document.getElementById("drop");
const input = document.getElementById("files");
const list = document.getElementById("list");
function show() {
  list.replaceChildren(...Array.from(input.files, f => {
    const li = document.createElement("li");
    li.textContent = f.name;
    return li;
  }));
}
input.addEventListener("change", show);
["dragenter", "dragover"].forEach(n => window.addEventListener(n, e => {
  e.preventDefault(); drop.classList.add("over");
}));
window.addEventListener("dragleave", e => { if (!e.relatedTarget) drop.classList.remove("over"); });
window.addEventListener("drop", e => {
  e.preventDefault(); drop.classList.remove("over");
  if (e.dataTransfer.files.length) { input.files = e.dataTransfer.files; show(); }
});
</script>"""

RESULT = """<h1>Your files are ready</h1>
<div class="card">
{% for f in files %}<div class="row"><span>{{ f.name }}</span>
<a class="btn" download="{{ f.name }}" href="data:text/markdown;base64,{{ f.data }}">Download</a></div>
{% endfor %}
{% for e in errors %}<p class="error">{{ e }}</p>{% endfor %}
<p><a class="btn" download="markdown-files.zip" href="data:application/zip;base64,{{ zip }}">Download all (zip)</a></p>
<p><a href="/">Convert more files</a></p>
</div>"""


def b64(data):
    return base64.b64encode(data).decode("ascii")


PRIVACY = """<div class="card text">
<h1>Privacy Policy</h1>
<p><b>Your files.</b> Files you upload are sent to our server only to convert them.
The application does not keep a copy after the conversion. Large uploads may be held
in a temporary file while the request is processed.</p>
<p><b>Accounts and tracking.</b> No account is needed. This application sets no cookies
and uses no analytics.</p>
<p><b>Hosting.</b> The site runs on a third-party hosting provider (Render), which may
record technical data such as IP address, time and requested page in its logs.
Error logs may include details about a file that failed to convert.</p>
<p><b>Sensitive files.</b> Please do not upload confidential or sensitive documents.</p>
<p><b>Contact.</b> {{ contact }}</p>
</div>"""


def layout(body, title):
    path = request.path if request.method != "POST" and request.path in ("/", "/privacy") else ""
    return render_template_string(LAYOUT, body=body, title=title, name=APP_NAME,
                                  site=SITE_URL, path=path, verify=GOOGLE_VERIFY)


def page(error=None, code=200):
    body = render_template_string(HOME, error=error, types=",".join(sorted(ALLOWED)),
                                  count=MAX_FILES, mb=MAX_MB)
    return layout(body, APP_NAME + " - PDF, Word, Excel to Markdown Converter"), code


def convert(f):
    ext = Path(f.filename).suffix.lower()
    if ext not in ALLOWED:
        raise ValueError("file type not supported")
    try:
        text = md.convert_stream(io.BytesIO(f.read()),
                                 stream_info=StreamInfo(extension=ext)).markdown
    except Exception:
        app.logger.exception("Conversion failed")
        raise ValueError("could not convert this file")
    if not text.strip():
        raise ValueError("no text found (scanned files are not supported)")
    return text.encode("utf-8")


@app.route("/", methods=["GET", "POST"])
def home():
    if request.method != "POST":
        return page()
    files = [f for f in request.files.getlist("files") if f.filename]
    if not files:
        return page("Please choose a file.", 400)
    if len(files) > MAX_FILES:
        return page(f"Please upload at most {MAX_FILES} files.", 400)

    done, errors = {}, []
    for f in files:
        filename = f.filename.replace("\\", "/").split("/")[-1]
        try:
            data = convert(f)
        except ValueError as e:
            errors.append(f"{filename}: {e}")
            continue
        stem = Path(filename).stem or "file"
        target, n = stem + ".md", 1
        while target.lower() in (k.lower() for k in done):
            target, n = f"{stem} ({n}).md", n + 1
        done[target] = data

    if not done:
        return page("; ".join(errors), 422)
    if len(files) == 1:
        target, data = next(iter(done.items()))
        return send_file(io.BytesIO(data), mimetype="text/markdown",
                         as_attachment=True, download_name=target)
    archive = io.BytesIO()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for target, data in done.items():
            z.writestr(target, data)
        if errors:
            z.writestr("errors.txt", "\n".join(errors))
    archive.seek(0)
    body = render_template_string(
        RESULT, errors=errors, zip=b64(archive.getvalue()),
        files=[{"name": k, "data": b64(v)} for k, v in done.items()])
    return layout(body, "Download - " + APP_NAME)


@app.route("/privacy")
def privacy():
    return layout(render_template_string(PRIVACY, contact=CONTACT), "Privacy Policy - " + APP_NAME)


@app.route("/robots.txt")
def robots():
    return app.response_class(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n",
                              mimetype="text/plain")


@app.route("/sitemap.xml")
def sitemap():
    urls = "".join(f"<url><loc>{SITE_URL}{p}</loc></url>" for p in ("/", "/privacy"))
    return app.response_class(
        '<?xml version="1.0" encoding="UTF-8"?>'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{urls}</urlset>',
        mimetype="application/xml")


@app.errorhandler(413)
def too_big(_):
    return page(f"Upload is larger than {MAX_MB} MB.", 413)

@app.route("/google4f8be9d330e4da18.html")
def google_verify_file():
    return "google-site-verification: google4f8be9d330e4da18.html"


if __name__ == "__main__":
    app.run(port=5000)
