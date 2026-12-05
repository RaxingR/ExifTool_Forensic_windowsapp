"""Unit tests for the Qt-free core.

NOTE: the ExifTool JSON below is a hand-written fixture that imitates the shape of
`exiftool -json -G0:1 -a -u -s` output, and `fake_exiftool` is a stand-in script used
only to exercise the subprocess plumbing. Neither is shipped in the application, and
neither replaces testing against your real ExifTool 13.65.
Run:  python -m unittest discover -s tests -v
"""
import json
import os
import stat
import sys
import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("EFS_DATA_DIR", tempfile.mkdtemp(prefix="efs_test_"))

from core.analysis import analyse_file
from core.exiftool_engine import ALLOWED_OPTIONS, ExifToolEngine, ExifToolError
from core.file_handler import FileError, kind_of, scan_folder, validate_file
from core.gps_analysis import extract_gps, parse_coordinate
from core.hash_engine import HashCancelled, compare_hashes, hash_file, identify_algorithm, normalize_hash
from core.history_db import HistoryDB
from core.metadata_parser import classify, parse_exiftool_json, split_key, topics_of
from core.report_engine import ReportContext, render_csv, render_html, render_json, render_txt, write_report
from core.settings_store import Settings
from core.timestamp_analysis import analyse_timestamps, parse_datetime

SAMPLE = {
    "SourceFile": "/tmp/x.jpg",
    "ExifTool:ExifTool:ExifToolVersion": 13.65,
    "File:System:FileName": "x.jpg",
    "File:System:FileSize": "2.1 MB",
    "File:System:FileModifyDate": "2024:03:01 09:00:00+05:30",
    "File:System:FileCreateDate": "2024:03:02 09:00:00+05:30",
    "File:File:FileType": "JPEG",
    "File:File:MIMEType": "image/jpeg",
    "File:File:ImageWidth": 4032,
    "EXIF:IFD0:Make": "ACME",
    "EXIF:IFD0:Model": "Cam<script>alert(1)</script>",
    "EXIF:IFD0:Software": "EditPro 3",
    "EXIF:IFD0:ModifyDate": "2024:02:10 12:00:00",
    "EXIF:ExifIFD:DateTimeOriginal": "2024:02:10 10:00:00",
    "EXIF:ExifIFD:CreateDate": "2024:02:10 10:00:00",
    "EXIF:ExifIFD:ISO": 200,
    "EXIF:GPS:GPSLatitudeRef": "North",
    "EXIF:GPS:GPSLatitude": "22 deg 34' 12.00\" N",
    "EXIF:GPS:GPSLongitudeRef": "East",
    "EXIF:GPS:GPSLongitude": "88 deg 21' 0.00\" E",
    "EXIF:GPS:GPSAltitude": "10.5 m Above Sea Level",
    "MakerNotes:Canon:SerialNumber": "=HYPERLINK(\"x\")",
    "XMP:XMP-xmp:CreatorTool": "EditPro 3",
    "XMP:XMP-xmp:MetadataDate": "2024:02:11 08:00:00+05:30",
    "ICC_Profile:ICC-header:ColorSpaceData": "RGB ",
    "Composite:Composite:ImageSize": "4032x3024",
}


def record_from_sample(path):
    from core.models import AnalysisRecord
    res = parse_exiftool_json(str(path), SAMPLE, "13.65", "2026-01-01T00:00:00+00:00")
    return AnalysisRecord(str(path), 123, {"sha256": "ab" * 32}, res.extracted_at, res)


class ParserTests(unittest.TestCase):
    def test_split_key_variants(self):
        self.assertEqual(split_key("EXIF:IFD0:Make"), ("EXIF", "IFD0", "Make"))
        self.assertEqual(split_key("IFD0:Make"), ("EXIF", "IFD0", "Make"))
        self.assertEqual(split_key("Make"), ("", "", "Make"))

    def test_categories(self):
        r = parse_exiftool_json("x", SAMPLE)
        cats = {e.name: e.category for e in r.entries}
        self.assertEqual(cats["FileName"], "File System")
        self.assertEqual(cats["Make"], "EXIF")
        self.assertEqual(cats["GPSLatitude"], "GPS")
        self.assertEqual(cats["SerialNumber"], "MakerNotes")
        self.assertEqual(cats["CreatorTool"], "XMP")
        self.assertEqual(cats["ColorSpaceData"], "ICC Profile")
        self.assertEqual(cats["ImageSize"], "Composite")
        self.assertEqual(cats["FileType"], "Format-Specific")

    def test_topics_and_duplicates(self):
        r = parse_exiftool_json("x", {"EXIF:IFD0:Make": "A", "XMP:XMP-x:Make (1)": "B"})
        self.assertEqual([e.name for e in r.entries], ["Make", "Make"])
        self.assertIn("Camera Information", topics_of(r.entries[0]))

    def test_errors_and_warnings_collected(self):
        r = parse_exiftool_json("x", {"ExifTool:ExifTool:Error": "Unknown file type",
                                      "ExifTool:ExifTool:Warning": ["w1", "w2"]})
        self.assertEqual(r.errors, ["Unknown file type"])
        self.assertEqual(r.warnings, ["w1", "w2"])

    def test_control_chars_sanitised(self):
        r = parse_exiftool_json("x", {"EXIF:IFD0:Artist": "a\x00b"})
        self.assertNotIn("\x00", r.entries[0].value)


class GpsTests(unittest.TestCase):
    def test_parse_variants(self):
        self.assertAlmostEqual(parse_coordinate("22 deg 34' 12.00\" N"), 22.57, places=5)
        self.assertAlmostEqual(parse_coordinate("88 deg 21' 0.00\" W"), -88.35, places=5)
        self.assertAlmostEqual(parse_coordinate("33.5", "South"), -33.5)
        self.assertAlmostEqual(parse_coordinate("-12.25"), -12.25)
        self.assertIsNone(parse_coordinate("abc"))
        self.assertIsNone(parse_coordinate("22 deg 75' 0\""))

    def test_extract(self):
        g = extract_gps(parse_exiftool_json("x", SAMPLE))
        self.assertTrue(g.valid)
        self.assertAlmostEqual(g.latitude, 22.57, places=5)
        self.assertAlmostEqual(g.longitude, 88.35, places=5)
        self.assertEqual(g.altitude, 10.5)
        self.assertIn("openstreetmap", g.osm_url)

    def test_absent_is_not_fabricated(self):
        g = extract_gps(parse_exiftool_json("x", {"EXIF:IFD0:Make": "A"}))
        self.assertFalse(g.present)
        self.assertFalse(g.valid)
        self.assertIsNone(g.latitude)
        self.assertEqual(g.osm_url, "")

    def test_out_of_range_and_null_island(self):
        bad = extract_gps(parse_exiftool_json("x", {"GPS:GPS:GPSLatitude": "95", "GPS:GPS:GPSLongitude": "10"}))
        self.assertFalse(bad.valid)
        null = extract_gps(parse_exiftool_json("x", {"GPS:GPS:GPSLatitude": "0", "GPS:GPS:GPSLongitude": "0"}))
        self.assertTrue(null.valid)
        self.assertTrue(null.notes)

    def test_quicktime_pair(self):
        r = parse_exiftool_json("x", {"QuickTime:Keys:GPSCoordinates": "22 deg 34' 12.00\" N, 88 deg 21' 0.00\" E, 10 m Above Sea Level"})
        g = extract_gps(r)
        self.assertTrue(g.valid)
        self.assertEqual(g.altitude, 10.0)


class TimestampTests(unittest.TestCase):
    def test_parse(self):
        dt, tz, zero = parse_datetime("2024:02:10 10:00:00+05:30")
        self.assertEqual(tz, "+05:30")
        self.assertFalse(zero)
        self.assertEqual(dt.utcoffset(), timedelta(hours=5, minutes=30))
        self.assertTrue(parse_datetime("0000:00:00 00:00:00")[2])
        self.assertEqual(parse_datetime("not a date"), (None, "", False))
        self.assertIsNotNone(parse_datetime("2024-02-10T10:00:00Z")[0])

    def test_report(self):
        rep = analyse_timestamps(parse_exiftool_json("x", SAMPLE))
        labels = dict(rep.key_rows)
        self.assertEqual(labels["DateTimeOriginal"].raw, "2024:02:10 10:00:00")
        self.assertEqual(labels["FileModifyDate"].kind, "File system")
        self.assertTrue(any("ModifyDate is later" in o for o in rep.observations))
        self.assertTrue(any("claims made by the file" in o for o in rep.observations))

    def test_zero_dates_flagged(self):
        rep = analyse_timestamps(parse_exiftool_json("x", {"EXIF:IFD0:ModifyDate": "0000:00:00 00:00:00"}))
        self.assertTrue(any("zero or invalid" in o for o in rep.observations))


class HashTests(unittest.TestCase):
    def test_hashes_and_cancel(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "a.bin"
            p.write_bytes(b"abc" * 100000)
            h = hash_file(p, ["sha256", "md5", "sha1"], chunk_size=4096)
            import hashlib
            self.assertEqual(h["sha256"], hashlib.sha256(b"abc" * 100000).hexdigest())
            self.assertEqual(h["md5"], hashlib.md5(b"abc" * 100000).hexdigest())
            with self.assertRaises(HashCancelled):
                hash_file(p, ["sha256"], cancelled=lambda: True)
            q = Path(d) / "b.bin"
            q.write_bytes(b"abc" * 100000)
            self.assertTrue(all(compare_hashes(h, hash_file(q, ["sha256", "md5", "sha1"])).values()))
            q.write_bytes(b"abd" * 100000)
            self.assertFalse(compare_hashes(h, hash_file(q, ["sha256"]))["sha256"])

    def test_normalise_identify(self):
        h = "A" * 64
        self.assertEqual(normalize_hash(f"SHA256: {h[:32]} {h[32:]}"), "a" * 64)
        self.assertEqual(identify_algorithm(h), "sha256")
        self.assertEqual(identify_algorithm("z" * 64), None)
        self.assertEqual(identify_algorithm("a" * 40), "sha1")


class FileTests(unittest.TestCase):
    def test_validate_and_scan(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "sub").mkdir()
            (Path(d) / "a.jpg").write_bytes(b"x")
            (Path(d) / "sub" / "b.mp4").write_bytes(b"x")
            (Path(d) / "c.txt").write_bytes(b"x")
            self.assertEqual(len(scan_folder(d)), 3)
            self.assertEqual(len(scan_folder(d, recursive=False)), 2)
            self.assertEqual([p.name for p in scan_folder(d, category="Video")], ["b.mp4"])
            with self.assertRaises(FileError):
                validate_file(d)
            with self.assertRaises(FileError):
                validate_file(Path(d) / "missing.jpg")
            self.assertEqual(kind_of("x.CR3"), "image")


FAKE = '''#!/usr/bin/env python3
import json, sys
args = sys.argv[1:]
open(sys.argv[0] + ".calls", "a").write(json.dumps(args) + "\\n")
if args == ["-ver"]:
    print("13.65"); sys.exit(0)
files = []
i = 0
while i < len(args):
    a = args[i]
    if a == "-@":
        files += [l.rstrip("\\n") for l in open(args[i + 1], encoding="utf-8") if l.strip()]; i += 2; continue
    if a == "-charset": i += 2; continue
    if not a.startswith("-"): files.append(a)
    i += 1
out = [{"SourceFile": f, "File:System:FileName": f.split("/")[-1], "EXIF:IFD0:Make": "ACME"} for f in files]
print(json.dumps(out, ensure_ascii=False))
'''


class EngineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.exe = Path(self.tmp.name) / "exiftool"
        self.exe.write_text(FAKE)
        self.exe.chmod(self.exe.stat().st_mode | stat.S_IEXEC)
        self.engine = ExifToolEngine(self.tmp.name, timeout=20)

    def tearDown(self):
        self.tmp.cleanup()

    def calls(self):
        f = Path(str(self.exe) + ".calls")
        return [json.loads(l) for l in f.read_text().splitlines()] if f.exists() else []

    def test_status_and_extract_ascii_and_unicode(self):
        st = self.engine.check()
        self.assertTrue(st.ready)
        self.assertEqual(st.version, "13.65")
        ev = Path(self.tmp.name) / "photo.jpg"
        ev.write_bytes(b"data")
        r = self.engine.extract(ev)
        self.assertEqual(r.value("Make"), "ACME")
        uni = Path(self.tmp.name) / "fotó_日本.jpg"
        uni.write_bytes(b"data")
        r2 = self.engine.extract(uni)
        self.assertEqual(r2.value("FileName"), "fotó_日本.jpg")
        self.assertIn("-@", self.calls()[-1])        # unicode path used the argument file
        self.assertEqual(ev.read_bytes(), b"data")   # evidence untouched

    def test_only_read_options_allowed(self):
        ev = Path(self.tmp.name) / "photo.jpg"
        ev.write_bytes(b"data")
        for bad in ("-overwrite_original", "-Make=Evil", "-delete_original", "-all="):
            with self.assertRaises(ExifToolError):
                self.engine._run([bad], [ev])
        self.assertFalse(any("overwrite" in a for c in self.calls() for a in c))
        self.assertTrue({"-json", "-G0:1", "-a", "-u", "-s"} <= ALLOWED_OPTIONS)

    def test_missing_engine(self):
        eng = ExifToolEngine(str(Path(self.tmp.name) / "nope"))
        os.environ["PATH"], old = "", os.environ.get("PATH", "")
        try:
            st = eng.check()
        finally:
            os.environ["PATH"] = old
        # the real default location does not exist in the test sandbox, so nothing is found
        if not st.found:
            self.assertIn("not found", st.message.lower())

    def test_analyse_file_integrity(self):
        self.engine.check()
        ev = Path(self.tmp.name) / "photo.jpg"
        ev.write_bytes(b"evidence")
        rec = analyse_file(self.engine, ev, ["sha256", "md5"], verify_after=True)
        self.assertEqual(rec.integrity, "unchanged")
        self.assertEqual(len(rec.sha256), 64)
        self.assertIn("md5", rec.hashes)


class ReportTests(unittest.TestCase):
    def setUp(self):
        self.rec = record_from_sample("/tmp/x.jpg")
        self.ctx = ReportContext(exiftool_version="13.65", case_number="C-1", investigator="R", notes="a<b>\nline2")

    def test_html_escapes_metadata(self):
        h = render_html([self.rec], self.ctx)
        self.assertNotIn("<script>alert(1)</script>", h)
        self.assertIn("&lt;script&gt;", h)
        self.assertIn("a&lt;b&gt;<br>line2", h)
        self.assertIn("authentic", h)

    def test_csv_neutralises_formulas(self):
        c = render_csv([self.rec], self.ctx)
        self.assertIn("'=HYPERLINK", c)
        self.assertNotIn(",=HYPERLINK", c)

    def test_json_roundtrip(self):
        d = json.loads(render_json([self.rec], self.ctx))
        self.assertEqual(d["report"]["exiftool_version"], "13.65")
        self.assertEqual(d["files"][0]["hashes"]["sha256"], "ab" * 32)
        self.assertEqual(d["files"][0]["metadata"]["GPS"][0]["group"], "GPS")
        self.assertTrue(d["report"]["limitations_and_disclaimer"])

    def test_txt_contains_required_sections(self):
        t = render_txt([self.rec], self.ctx)
        for needle in ("ExifTool version : 13.65", "SHA-256", "INVESTIGATION NOTES", "LIMITATIONS AND FORENSIC DISCLAIMER", "[GPS]"):
            self.assertIn(needle, t)

    def test_write_refuses_evidence_overwrite_and_writes_files(self):
        with tempfile.TemporaryDirectory() as d:
            ev = Path(d) / "x.jpg"
            ev.write_bytes(b"orig")
            rec = record_from_sample(ev)
            with self.assertRaises(ValueError):
                write_report(ev, "txt", [rec], self.ctx)
            self.assertEqual(ev.read_bytes(), b"orig")
            for fmt in ("txt", "csv", "json", "html"):
                p = write_report(Path(d) / f"r.{fmt}", fmt, [rec], self.ctx)
                self.assertGreater(p.stat().st_size, 100)


class SettingsHistoryTests(unittest.TestCase):
    def test_settings_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            s = Settings(Path(d) / "s.json")
            s.set("theme", "light")
            s.add_recent("a")
            s.add_recent("b")
            s.add_recent("a")
            self.assertEqual(Settings(Path(d) / "s.json").recent_files(), ["a", "b"])
            self.assertEqual(Settings(Path(d) / "s.json").get("theme"), "light")
            with self.assertRaises(KeyError):
                s.set("bogus", 1)

    def test_history(self):
        with tempfile.TemporaryDirectory() as d:
            db = HistoryDB(Path(d) / "h.sqlite3")
            db.add(record_from_sample("/tmp/x.jpg"))
            rows = db.recent()
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["file_type"], "JPEG")
            db.clear()
            self.assertEqual(db.recent(), [])


if __name__ == "__main__":
    unittest.main()


class HashReportTests(unittest.TestCase):
    def test_hash_report_formats(self):
        from core.hash_engine import render_hash_report
        items = [{"path": "/x/a.bin", "size": 3, "hashes": {"sha256": "ab" * 32, "md5": "cd" * 16}, "computed_at": "t"}]
        cmp_ = {"a": "/x/a.bin", "b": "/x/b.bin", "results": {"sha256": False}}
        self.assertIn("DIFFERENT", render_hash_report(items, "txt", cmp_))
        self.assertEqual(json.loads(render_hash_report(items, "json", cmp_))["items"][0]["size"], 3)
        self.assertEqual(render_hash_report(items, "csv").count("\r\n"), 3)

    def test_failed_record(self):
        from core.analysis import failed_record
        rec = failed_record("/definitely/missing.jpg", "boom")
        self.assertEqual(rec.status, "error")
        self.assertEqual(rec.result.errors, ["boom"])
