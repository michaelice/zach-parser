# Portions adapted from RAGFlow. Changes for zach-parser include parser integration and local execution.
# Upstream portions are licensed under Apache-2.0. See THIRD_PARTY.md.
import openpyxl
import xlrd
from io import BytesIO

from zach_parser.common.types_utils import get_random_uuid
from zach_parser.common.log_utils import get_logger

logger = get_logger(__name__)


def parse_excel_row_format(data, method):
    pass
    result = []


    try:
        wb = openpyxl.load_workbook(BytesIO(data), data_only=True)
        is_xls = False
        logger.info("xlsx format")
    except Exception:
        wb = xlrd.open_workbook(file_contents=data)
        is_xls = True
        logger.info("xls format")

    for sheet in (wb.sheets() if is_xls else wb.worksheets):
        rows = []

        if is_xls:
            for row_idx in range(sheet.nrows):
                rows.append(sheet.row_values(row_idx))
        else:
            rows = list(sheet.iter_rows(values_only=True))

        if not rows:
            continue

        headers = rows[0]
        has_header = all(headers)


        for row in rows[1:] if has_header else rows:
            clean_values = []

            for j in range(len(headers)):
                cell_value = row[j] if j < len(row) and row[j] is not None else ""
                cell_value = str(cell_value).strip()
                if not cell_value:
                    continue
                if method == "ROW_HEADER" and has_header:
                    clean_values.append(f"{headers[j]}:{cell_value}")
                else:
                    clean_values.append(cell_value)

            if clean_values:
                result.append("\n".join(clean_values))

    return result


def parse_excel_first_col_group_by_column(data):
    pass
    result = []


    try:
        wb = openpyxl.load_workbook(BytesIO(data), data_only=True)
        is_xls = False
    except Exception:
        wb = xlrd.open_workbook(file_contents=data)
        is_xls = True

    for sheet in (wb.sheets() if is_xls else wb.worksheets):
        rows = []

        if is_xls:
            for row_idx in range(sheet.nrows):
                rows.append(sheet.row_values(row_idx))
        else:
            rows = list(sheet.iter_rows(values_only=True))


        if not rows or len(rows[0]) <= 1:
            continue


        column_outputs = ['' for _ in range(len(rows[0]) - 1)]


        for row in rows:
            row_header = str(row[0]).strip() if row[0] is not None else ""
            if not row_header:
                continue


            for j in range(1, len(row)):
                cell_value = str(row[j]).strip() if row[j] is not None else ""
                if cell_value:
                    column_outputs[j - 1] += f"{row_header}: {cell_value}\n"


        filtered_outputs = [col.rstrip("\n") for col in column_outputs if col.strip()]
        result.extend(filtered_outputs)

    return result


def parse_excel_group_columns(data):
    pass
    result = []


    try:
        wb = openpyxl.load_workbook(BytesIO(data), data_only=True)
        is_xls = False
    except Exception:
        wb = xlrd.open_workbook(file_contents=data)
        is_xls = True

    for sheet in (wb.sheets() if is_xls else wb.worksheets):
        rows = []

        if is_xls:
            for row_idx in range(sheet.nrows):
                rows.append(sheet.row_values(row_idx))
        else:
            rows = list(sheet.iter_rows(values_only=True))


        if not rows or len(rows[0]) <= 1:
            continue


        column_outputs = ['' for _ in range(len(rows[0]))]


        for row in rows:
            for j in range(len(row)):
                cell_value = str(row[j]).strip() if row[j] is not None else ""
                if cell_value:
                    column_outputs[j] += f"{cell_value}\n"


        filtered_outputs = [col.rstrip("\n") for col in column_outputs if col.strip()]
        result.extend(filtered_outputs)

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


class RAGExcelParser:
    def __call__(self, binary, parser_config):
        method = get_rule_config(parser_config["rules"])
        logger.info(f"EXCEL parser rule={method}")
        return self.load(binary, method)

    @classmethod
    def load(cls, data, method):

        if "ROW" in method:
            parsed_result = parse_excel_row_format(data, method)
        else:
            if method == "COLUMN_HEADER":
                parsed_result = parse_excel_first_col_group_by_column(data)
            else:
                parsed_result = parse_excel_group_columns(data)

        res = analyse_table(parsed_result)
        return res
