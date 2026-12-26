import tempfile
import unittest
from pathlib import Path
from bridge_core import Pair, add_pair, load_pairs, store_pairs, DryRunRouter

class Tests(unittest.TestCase):
    def test_pairs_persist_unicode(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"pairs.json"
            pairs=[Pair("家庭群","Family")]
            store_pairs(path,pairs)
            self.assertEqual(load_pairs(path),pairs)
    def test_disallow_multiple_destinations(self):
        with self.assertRaises(ValueError):
            add_pair([Pair("Amy","Amy WA")],Pair("amy","Other"))
        with self.assertRaises(ValueError):
            add_pair([Pair("Amy","Amy WA")],Pair("Ben","amy wa"))
    def test_edit(self):
        self.assertEqual(add_pair([Pair("A","B")],Pair("A","C"),0),[Pair("A","C")])
    def test_bidirectional(self):
        r=DryRunRouter()
        r.start(Pair("微信","WA"))
        self.assertEqual(r.preview("WeChat","hello","1").destination_name,"WA")
        self.assertEqual(r.preview("WhatsApp","reply","2").destination_name,"微信")
        self.assertIsNone(r.preview("WeChat","hello","1"))
        self.assertIsNone(r.preview("WhatsApp","loop","3",forwarded=True))
    def test_pause(self):
        r=DryRunRouter()
        r.start(Pair("A","B"))
        r.pause()
        with self.assertRaises(ValueError): r.preview("WeChat","hello")
    def test_no_empty_pairs(self):
        with self.assertRaises(ValueError): Pair("","WA")
    def test_no_invalid_origin(self):
        r=DryRunRouter(); r.start(Pair("A","B"))
        with self.assertRaises(ValueError): r.preview("invalid","hello")
    def test_reject_blank_message(self):
        r=DryRunRouter(); r.start(Pair("A","B"))
        with self.assertRaises(ValueError): r.preview("WeChat"," ")
    def test_detection_report(self):
        import json
        from bridge_core import detection_summary
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.json"
            wechat = dict(app="WeChat", controls=63, control_types={"ControlType.Button": 24})
            whatsapp = dict(app="WhatsApp", controls=5,
                            control_types={"ControlType.Window": 1, "ControlType.Pane": 4})
            path.write_text(json.dumps({"windows": [wechat, whatsapp, wechat]}), encoding="utf-8-sig")
            summary = detection_summary(path)
            self.assertIn("WeChat: Detected (2", summary)
            self.assertIn("WhatsApp: Detected (1", summary)
            self.assertEqual(summary.count("Only windows and panes"), 1)
            path.write_text('{"windows":[]}', encoding="utf-8")
            self.assertEqual(detection_summary(path).count("No matching window"), 2)

if __name__=="__main__": unittest.main()
