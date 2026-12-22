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
if __name__=="__main__": unittest.main()
