"""Join explicitly continued tables with compatible headers on adjacent pages."""
import re
from html import escape
from bs4 import BeautifulSoup


def grid(chunk):
    soup = BeautifulSoup(chunk["content"], "html.parser")
    caption = soup.find("caption")
    rows = []
    for tr in soup.find_all("tr"):
        cells = tr.find_all(["td", "th"], recursive=False)
        if any(c.get("colspan", "1") != "1" or c.get("rowspan", "1") != "1" for c in cells):
            return None
        rows.append([c.get_text(strip=True) for c in cells])
    if len(rows) < 2 or not rows[0] or any(len(r) != len(rows[0]) for r in rows):
        return None
    head, data = rows[0], rows[1:]
    # Ignore numeric header noise only when the entire data column is empty.
    cols = [i for i, h in enumerate(head) if not (h.isdigit() and all(not r[i] for r in data))]
    groups = []
    for i in cols:
        if groups and head[i] == "目" and head[groups[-1][0]] == "项":
            groups[-1].append(i)
        else:
            groups.append([i])
    head = ["".join(head[i] for i in g) for g in groups]
    data = [["".join(row[i] for i in g) for g in groups] for row in data]
    for row in data:
        for i in range(len(row)-1):
            if head[i:i+2] == ["序号", "项目"] and not row[i+1]:
                pair = re.fullmatch(r"(\d+)\s+(.+)", row[i])
                reverse = re.fullmatch(r"([^\d]+)\s+(\d+)", row[i])
                if pair:
                    row[i:i+2] = pair.groups()
                elif reverse:
                    row[i:i+2] = list(reversed(reverse.groups()))
    return caption.get_text(strip=True) if caption else "", head, data


def merge_continuations(chunks):
    output, last = [], None
    for chunk in chunks:
        if chunk.get("content_type") == "TABLE" and chunk.get("page_idx"):
            page = chunk["page_idx"][0]
            if last and page == last["page_idx"][-1] + 1:
                right = grid(chunk)
                left = grid(last)
                if (right and left and right[1] == left[1] and
                        re.search(r"^(续表|表\s*\d*\s*[（(]?续|continued\b|table\b.*\bcontinued\b)", right[0], re.I)):
                    extra = last["extra_data"]
                    if "fragments" not in extra:
                        extra["fragments"] = [dict(content=last["content"], pages=list(last["page_idx"]),
                                                   metadata=dict(extra))]
                        extra["row_pages"] = [last["page_idx"][0]] * len(left[2])
                    extra["fragments"].append(dict(content=chunk["content"], pages=list(chunk["page_idx"]),
                                                   metadata=chunk["extra_data"]))
                    extra["row_pages"].extend([page] * len(right[2]))
                    last["page_idx"].append(page)
                    def row(values, tag):
                        return "<tr>" + "".join(f"<{tag}>{escape(v)}</{tag}>" for v in values) + "</tr>"
                    last["content"] = ("<table><caption>" + escape(left[0]) + "</caption>" + row(left[1], "th")
                                       + "".join(row(r, "td") for r in left[2]+right[2]) + "</table>")
                    continue
            last = chunk
        output.append(chunk)
    return output
