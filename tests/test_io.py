import json
import threading
import unittest
from http.client import HTTPConnection
from importlib.util import find_spec
from io import BytesIO
from zipfile import ZipFile

from skillbridge.server import make_server
from skillbridge.documents import extract, LIMIT


class DocumentTests(unittest.TestCase):
    def test_docx(self):
        document = BytesIO()
        with ZipFile(document, "w") as z:
            z.writestr("word/document.xml", """<w:document xmlns:w="urn:word">
            <w:p><w:r><w:t>Py</w:t></w:r><w:r><w:t>thon</w:t></w:r></w:p>
            <w:p><w:r><w:t>SQL</w:t></w:r></w:p></w:document>""")
        self.assertEqual(extract("docx", document.getvalue()), "Python\nSQL")

    @unittest.skipUnless(find_spec("pypdf"), "Install the optional PDF dependency")
    def test_pdf(self):
        from pypdf import PdfWriter
        from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject as Name
        pdf = PdfWriter()
        page = pdf.add_blank_page(300, 200)
        font = DictionaryObject({Name("/Type"): Name("/Font"), Name("/Subtype"): Name("/Type1"),
                                 Name("/BaseFont"): Name("/Helvetica")})
        page[Name("/Resources")] = DictionaryObject({Name("/Font"): DictionaryObject({Name("/F1"):font})})
        stream = DecodedStreamObject()
        stream.set_data(b"BT /F1 12 Tf 10 100 Td (Python and SQL) Tj ET")
        page[Name("/Contents")] = stream
        buf = BytesIO()
        pdf.write(buf)
        self.assertIn("Python and SQL", extract("pdf", buf.getvalue()))

    def test_invalid_input(self):
        for ext, content in [("txt",b""), ("txt",b"\x00"), ("docx",b"bad"),
                             ("exe",b"test"), ("txt", b"x"*(LIMIT+1))]:
            with self.assertRaises(ValueError):
                extract(ext, content)


class ApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = make_server(0)
        cls.worker = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.worker.join()

    def request(self, path="/api/analyze", data=None, **headers):
        conn = HTTPConnection("127.0.0.1", self.server.server_port, timeout=3)
        try:
            headers.setdefault("Content-Type","application/json")
            conn.request("GET" if data is None else "POST", path, data, headers)
            response = conn.getresponse()
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            return response.status, response.read()
        finally:
            conn.close()

    def test_analysis(self):
        status, example = self.request("/example.json")
        self.assertEqual(status, 200)
        status, body = self.request(data=example)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["reports"][0]["matched"], 8)

    def test_import(self):
        status, body = self.request("/api/extract", b"Python", **{
            "Content-Type":"application/octet-stream", "X-File-Type":"txt"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["text"], "Python")

    def test_reject_bad_requests(self):
        self.assertEqual(self.request(data=b"{")[0], 400)
        self.assertEqual(self.request(data=b"{}")[0], 422)
        self.assertEqual(self.request(data=b"{}", **{"Content-Type":"text/plain"})[0], 415)
        self.assertEqual(self.request(data=b"{}", Origin="https://example.org")[0], 403)
        self.assertEqual(self.request("/", Host="bad.example")[0], 403)
        self.assertEqual(self.request("/../engine.py")[0], 404)

    def test_static_assets(self):
        for path in ("/", "/style.css", "/app.js", "/bridge.svg", "/logo.svg", "/api/health"):
            self.assertEqual(self.request(path)[0], 200)
