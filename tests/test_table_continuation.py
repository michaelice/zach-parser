import unittest
from zach_parser.core.table_continuation import merge_continuations


def fragment(page, title, header="Value", value="one"):
    return {"content_type":"TABLE", "page_idx":[page], "extra_data":{},
            "content":f"<table><caption>{title}</caption><tr><th>{header}</th></tr><tr><td>{value}</td></tr></table>"}


class ContinuationTests(unittest.TestCase):
    def test_repeated_headers_and_originals(self):
        out = merge_continuations([fragment(1,"Observations"),fragment(2,"Continued",value="two"),
                                   fragment(3,"Continued",value="three")])
        self.assertEqual(len(out),1)
        self.assertEqual(out[0]["extra_data"]["row_pages"],[1,2,3])
        self.assertEqual(len(out[0]["extra_data"]["fragments"]),3)
        self.assertEqual(out[0]["content"].count("<th>"),1)
        self.assertIn("three",out[0]["content"])

    def test_keep_separate(self):
        for rhs in [fragment(3,"Continued"),fragment(2,"New table"),fragment(2,"Continued",header="Other")]:
            self.assertEqual(len(merge_continuations([fragment(1,"Observations"),rhs])),2)
