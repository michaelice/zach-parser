# Local verification

All 60 original Python modules are present under the `zach_parser` package. The source has been edited for local storage, deployment, privacy, offline resources, office conversion and table continuation. Path coverage does not establish identical results across every configuration.

## Execution

The service was built for Linux ARM64 with Python 3.11. The container ran as a non-root user with a read-only runtime mount. The two-page scan was also reprocessed after fetching all required resources from public sources into an empty directory. The scores matched the reference run. HTTP checks covered the offline documentation asset, upload, job submission, status polling and result retrieval. TXT, PNG, PPTX, DOC, XLS and a two-page scanned PDF produced parsed content in the container. A DOCX conversion returned a PDF whose extracted text contained the expected marker. A one-page range was accepted, a duplicate request was rejected, and cancellation was verified against job status.

Local native HTTP tests also retrieved the expected marker from CSV, DOC, DOCX, HTML, JSON, JSONL, Markdown, PNG, PPT, PPTX, TXT, XLS and XLSX inputs. These are smoke tests, not blanket format guarantees. GPU execution, external storage, the external vision service, callback delivery to a real endpoint and production load were not qualified.

## Chinese scanned table

The test used pages 6 and 7 of the [published GB 3838-2002 scan](https://www.mee.gov.cn/ywgz/fgbz/bz/bzwb/shjbh/shjzlbz/200206/W020061027509896672057.pdf), each a scanned image without selectable text. Table 3 shares those pages with neighboring tables, text and notes. The reference has two groups of three columns on each physical row. No reference values were supplied to the service.

Originally Table 3 was returned as two independent chunks. In this edition the container returned one table spanning both pages. Its first 28 data rows came from the first page and its final 12 from the second. All 40 data rows had six cells, and the adjacent tables remained separate. A score by visual row and side, ignoring whitespace only, gave the following counts out of 80.

| Field | Exact matches |
| --- | ---: |
| Identifier | 79 |
| Item name | 59 |
| Numerical value including signs and footnotes | 75 |

All record positions were present. One identifier was empty, and some names and values were misread or missing. Do not treat the extracted values as regulatory reference data. See the [cell-by-cell audit](table-audit.csv). The source scan and raw job objects are intentionally excluded from the package. Chinese strings in the audit are reference and OCR data.

To check another run on the same excerpt, use the test client and the reviewed columns in the audit file. The scoring script requires beautifulsoup4.

```sh
python3 tests/http_check.py /path/to/two-page-excerpt.pdf --output /tmp/study-result.json
python3 tests/score_table.py /tmp/study-result.json docs/table-audit.csv /tmp/study-audit.csv
python3 -m unittest discover -s tests
```
