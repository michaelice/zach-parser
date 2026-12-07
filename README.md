# zach-parser

zach-parser turns documents into structured JSON using OCR, layout recognition and table extraction. It builds on RAGFlow and DeepDoc by the InfiniFlow Authors. This edition adds a local HTTP service, background jobs, office conversion and support for merging explicitly continued tables across scanned pages.

Project-specific material is available for noncommercial study under the [study license](LICENSE). Upstream portions retain their [original licenses and notices](THIRD_PARTY.md).

## Start the service locally

Install Python 3.9 or newer, curl, Docker and its Compose plugin. Prepare the runtime from public sources with the command below. The downloader checks SHA-256 digests. Models, language data and browser assets are stored outside the source tree. The initial build and runtime setup require network access. The first startup also builds a local dictionary cache.

```sh
export ZACH_PARSER_RUNTIME_DIR="$(pwd)/../parser-runtime"
python3 tools/fetch_runtime.py "$ZACH_PARSER_RUNTIME_DIR"
docker compose up --build -d
curl --fail --retry 30 --retry-connrefused --retry-delay 2 http://127.0.0.1:8080/openapi.json
```

Open the interactive API at [local documentation](http://127.0.0.1:8080/local_docs). The service binds to the loopback interface. Use one server process because job state is in memory. Uploaded documents, images and parsed results remain in the local volume until you delete them. Job status expires after completion. Anyone with local access to an object URL can read it. Use this service only with trusted local clients and inputs.

## Upgrading to v0.3.0

Python callers must import `zach_parser`. The ASGI entry point is `zach_parser.app:app`. Rename any environment overrides from the previous release to the `ZACH_PARSER_` prefix before restarting. Rerun the runtime preparation command above to create the renamed dictionary file. Keep the same Compose project and object volume to preserve uploaded documents. The default service environment is `OBJECT_STORAGE`. If using a CDN, select `CDN` and supply its complete upload URL with `ZACH_PARSER_SERVICE_CDN_UPLOAD_URL`. Pass service overrides into the container through the Compose service’s `environment` section. The HTTP routes and response format are unchanged.

## Parse a document

Upload a file to `POST /loader/upload`. Submit its returned URL and the original filename to `POST /loader/deep_parse/async` with a new request identifier. Poll `POST /loader/status` with the same identifier. On success the response's `data` field contains the URL of a JSON array. Each chunk includes its type, page indexes, text or HTML and metadata. A successful HTTP status alone does not indicate that the parsing job succeeded.

The included client performs every step and can check for expected text. Use Python with the requests package installed.

```sh
printf 'Study sample\n' > /tmp/study-input.txt
python3 tests/http_check.py /tmp/study-input.txt --expect 'Study sample'
python3 tests/http_check.py /path/to/scan.pdf --output /tmp/result.json
docker compose down
```

## Features and limitations

- All document readers use the `zach_parser` Python package. Readers cover PDF, DOC/DOCX, PPT/PPTX, XLS/XLSX, delimited text, HTML, Markdown, JSON, JSONL and images. Office conversion runs in a temporary profile. Exact pagination can depend on installed fonts.
- PDF jobs support OCR, layout analysis and page ranges. The parser joins adjacent tables with an explicit continuation caption and compatible column headers. It retains the fragment HTML and per-row page indexes in the merged table metadata. Missing labels, complex spanning cells or incompatible headers can leave tables separate. OCR can misread characters and numerical values. Review [the scan audit](docs/verification.md).
- The original storage adapters and vision integration remain available. Local storage is the default. External callbacks, input downloads and vision endpoints require the corresponding operator allowlist (`ZACH_PARSER_CALLBACK_HOSTS`, `ZACH_PARSER_INPUT_HOSTS`, `ZACH_PARSER_VISION_HOSTS`). Use comma-separated host names including any nondefault port. Setting up an external service may transfer document content. Do not use external integrations for private documents.
- For optional visual descriptions, use the provider-neutral `http` protocol in the vision configuration. The configured endpoint must accept multimodal chat completion requests.
- The service also exposes `POST /document/conversion` and `POST /loader/kill_task`. See the local API for form fields. Storage credentials and endpoint URLs have no deployment-specific defaults. Supply optional settings through environment variables of the form `ZACH_PARSER_<SECTION>_<KEY>` shown by the section and key names in `zach_parser/config/service_conf.yaml`.
- Third-party packages, fonts and models have separate terms. The source package excludes deployment history, private configuration, sample archives and binary runtimes. See the third-party notices before redistributing any upstream material.
