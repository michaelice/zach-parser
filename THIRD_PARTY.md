# Third-party material

This project adapts RAGFlow and its DeepDoc parser. The upstream reference is [RAGFlow v0.15.1](https://github.com/infiniflow/ragflow/tree/1160b58b6e13cc11422c153f4124d682d87de67b). Copyright 2024 The InfiniFlow Authors. All Rights Reserved. Upstream code remains available under the [Apache License 2.0](LICENSES/Apache-2.0.txt). The noncommercial study terms do not restrict rights granted under upstream licenses.

Adaptations cover parser integration, document chunking, deployment, resource loading, office conversion and local storage. The following paths include upstream code or adaptations.

- `zach_parser/common/config.py`
- `zach_parser/common/file_utils.py`
- `zach_parser/common/types_utils.py`
- `zach_parser/parserground/parser/docx_parser.py`
- `zach_parser/parserground/parser/excel_parser.py`
- `zach_parser/parserground/parser/html_parser.py`
- `zach_parser/parserground/parser/json_parser.py`
- `zach_parser/parserground/parser/markdown_parser.py`
- `zach_parser/parserground/parser/pdf_parser.py`
- `zach_parser/parserground/parser/pptx_parser.py`
- `zach_parser/parserground/parser/txt_parser.py`
- `zach_parser/parserground/vision/__init__.py`
- `zach_parser/parserground/vision/layout_recognizer.py`
- `zach_parser/parserground/vision/ocr.py`
- `zach_parser/parserground/vision/operators.py`
- `zach_parser/parserground/vision/postprocess.py`
- `zach_parser/parserground/vision/recognizer.py`
- `zach_parser/parserground/vision/seeit.py`
- `zach_parser/parserground/vision/t_ocr.py`
- `zach_parser/parserground/vision/t_recognizer.py`
- `zach_parser/parserground/vision/table_structure_recognizer.py`
- `zach_parser/rag/nlp/__init__.py`
- `zach_parser/rag/nlp/rag_tokenizer.py`
- `zach_parser/rag/storage/__init__.py`
- `zach_parser/rag/storage/minio_conn.py`
- `zach_parser/rag/storage/s3_conn.py`
- `zach_parser/rag/templates/general.py`
- `zach_parser/rag/templates/picture.py`
- `zach_parser/rag/templates/presentation.py`

Runtime model weights, dictionaries, language data and documentation assets are fetched separately. See the public resource manifest under `tools/`. They retain their respective terms. Python and operating system packages are installed during the container build and retain their own licenses and notices.
