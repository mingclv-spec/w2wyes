import unittest
from live import Row, Session


class Fake:
    def __init__(self):
        self.rows = [Row((0,), True, 'old')]
        self.sent = []

    def read(self):
        return self.rows.copy()

    def send(self, text):
        self.sent.append(text)

    def add(self, text, incoming=True):
        self.rows.append(Row((len(self.rows),), incoming, text))


class LiveTests(unittest.TestCase):
    def setUp(self):
        self.a, self.b = Fake(), Fake()
        self.s = Session([self.a, self.b], True)

    def test_no_replay_or_echo(self):
        self.s.tick()
        self.a.add('你好')
        self.s.tick()
        self.b.add('你好', False)
        self.b.add('你好')
        self.s.tick()
        self.s.tick()
        self.assertEqual(self.b.sent, ['你好'])
        self.assertFalse(self.a.sent)

    def test_reverse(self):
        self.b.add('hello')
        self.s.tick()
        self.assertEqual(self.a.sent, ['hello'])

    def test_monitor(self):
        s = Session([self.a, self.b])
        self.a.add('sample')
        self.assertEqual(s.tick(), [(0, 'sample')])
        self.assertFalse(self.b.sent)

    def test_scroll(self):
        self.a.rows.clear()
        self.a.add('changed')
        with self.assertRaises(ValueError):
            self.s.tick()
        self.assertTrue(self.s.stopped)

    def test_multiple(self):
        self.a.add('a')
        self.b.add('b')
        with self.assertRaises(ValueError):
            self.s.tick()
        self.assertFalse(self.a.sent or self.b.sent)

    def test_failure_no_retry(self):
        def uncertain(text):
            self.b.sent.append(text)
            raise RuntimeError()
        self.b.send = uncertain
        self.a.add('once')
        with self.assertRaises(RuntimeError):
            self.s.tick()
        self.s.tick()
        self.assertEqual(self.b.sent, ['once'])

    def test_stop(self):
        self.s.stopped = True
        self.a.add('skip')
        self.s.tick()
        self.assertFalse(self.b.sent)

    def test_draft_preserved(self):
        from live import Client
        from types import SimpleNamespace
        c = Client.__new__(Client)
        c.composer = lambda: SimpleNamespace(iface_value=SimpleNamespace(CurrentValue="draft"))
        with self.assertRaisesRegex(ValueError, "Existing draft"):
            c.send("new")

    def test_rate_limit(self):
        self.a.add("first")
        self.s.tick()
        self.a.add("second")
        with self.assertRaisesRegex(ValueError, "Rate limit"):
            self.s.tick()
        self.assertEqual(self.b.sent, ["first"])
