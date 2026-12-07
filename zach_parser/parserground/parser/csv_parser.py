import chardet
import csv
import io
from io import BytesIO

from zach_parser.common.types_utils import get_random_uuid
from zach_parser.common.log_utils import get_logger

logger = get_logger(__name__)


def parse_csv_row_format(input_stream, method, encoding='utf-8'):
    pass
    result = []


    text_stream = io.TextIOWrapper(input_stream, encoding=encoding)
    try:
        csv_reader = csv.reader(text_stream)
        all_lines = list(csv_reader)
        if not all_lines:
            return result

        headers = all_lines[0]

        for row in all_lines[1:]:
            line = ""
            for j in range(len(headers)):

                cell_value = row[j] if j < len(row) else ""
                cell_value = cell_value.replace("\n", "")
                if method == "ROW_HEADER":
                    line += f"{headers[j]}:{cell_value}\n"
                else:
                    line += f"{cell_value}\n"
            result.append(line)
    finally:

        text_stream.close()

    return result


def parse_csv_first_col_group_by_column(input_stream, encoding='utf-8'):
    pass
    result = []


    text_stream = io.TextIOWrapper(input_stream, encoding=encoding)
    try:

        csv_reader = csv.reader(text_stream)
        all_lines = list(csv_reader)
        if not all_lines:
            return result


        max_cols = max(len(row) for row in all_lines)


        if max_cols <= 1:
            return result


        column_outputs = ["" for _ in range(max_cols - 1)]


        for row in all_lines:

            if not row:
                continue


            row_header = row[0].replace("\n", "").strip()


            row += [""] * (max_cols - len(row))


            for j in range(1, max_cols):
                cell_value = row[j].replace("\n", "").strip()
                column_outputs[j - 1] += f"{row_header}:{cell_value}\n"

        result = column_outputs
    finally:
        text_stream.close()

    return result


def parse_csv_group_columns(
        input_stream,
        skip_header=False,
        skip_first_column=False,
        encoding="utf-8"
):
    pass
    result = []


    text_stream = io.TextIOWrapper(input_stream, encoding=encoding)
    try:

        csv_reader = csv.reader(text_stream)
        all_rows = list(csv_reader)


        if not all_rows:
            return result


        if skip_header:
            all_rows = all_rows[1:]
            if not all_rows:
                return result


        max_cols = max(len(row) for row in all_rows)


        start_col_index = 1 if skip_first_column else 0


        if start_col_index >= max_cols:
            return result


        column_count = max_cols - start_col_index
        column_outputs = ["" for _ in range(column_count)]


        for row in all_rows:

            row += [""] * (max_cols - len(row))


            for col_index in range(start_col_index, max_cols):
                cell_value = row[col_index].replace("\n", "").strip()

                column_outputs[col_index - start_col_index] += cell_value + "\n"

        return column_outputs
    finally:
        text_stream.close()


def detect_encoding_from_bytes(byte_data):
    pass
    try:
        result = chardet.detect(byte_data)
        detected = result["encoding"] or "utf-8"

        if "GB" in detected.upper():
            return "gb18030"
        return detected
    except Exception as e:
        logger.warning(f"Falling back to another encoding")
        return "utf-8"


def read_csv_as_text(file_stream):

    byte_data = file_stream.read(4096)
    encoding = detect_encoding_from_bytes(byte_data)
    logger.info(f"Detected encoding {encoding}")


    file_stream.seek(0)


    lines = file_stream.read().decode(encoding, errors="replace").splitlines()


    lines = [line.strip() for line in lines if line.strip()]


    result = []
    for line in lines:
        result.append(line)

    return result


def analyse_table(data):
    cks_by_page = []
    for sec in data:
        element_text = {"id": get_random_uuid(),
                        "content": sec,
                        "content_type": "TEXT",
                        "page_idx": [1],
                        "extra_data": {}
                        }

        cks_by_page.append(element_text)

    return cks_by_page


def get_rule_config(parser_rules):
    parser_rule = "ROW_HEADER"
    for item in parser_rules:
        if item["rule_method"] == "3":
            parser_rule = item["feature_value"][0]
    return parser_rule


class RAGCsvParser:
    def __call__(self, binary, parser_config):
        data = BytesIO(binary)
        method = get_rule_config(parser_config["rules"])
        logger.info(f"csv parser rule={method}")
        return self.load(data, method)

    @classmethod
    def load(cls, data, method):

        data.seek(0)
        sample = data.read(4096)
        encoding = detect_encoding_from_bytes(sample)
        logger.info(f"Detected file encoding {encoding}")
        data.seek(0)


        if "ROW" in method:
            parsed_result = parse_csv_row_format(data, method, encoding=encoding)
        else:
            if method == "COLUMN_HEADER":
                parsed_result = parse_csv_first_col_group_by_column(data, encoding=encoding)
            else:
                parsed_result = parse_csv_group_columns(data, encoding=encoding)

        res = analyse_table(parsed_result)
        return res
