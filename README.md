# MD File Converter

A simple web app that converts files to Markdown (.md), built with
[Flask](https://flask.palletsprojects.com/) and
[Microsoft MarkItDown](https://github.com/microsoft/markitdown).

## Features
- Upload a file and download it as `.md`
- Supports PDF, Word, PowerPoint, Excel, HTML and CSV
- Maximum file size: 10 MB

## Run locally
```bash
pip install -r requirements.txt
python web.py
```
Then open http://127.0.0.1:5000

## Deploy
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn web:app --timeout 120`

## Limitations
- Scanned (image-only) PDFs are not supported
- The original layout is not preserved
