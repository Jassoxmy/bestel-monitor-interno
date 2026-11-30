import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import monitor_bestel as m

class StateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        m.DB_PATH = Path(self.temp.name) / 'test.db'
        self.db = m.connect_db()
        self.resource = {'id': 'down_nodes', 'title': 'Down Nodes', 'url': 'https://example.com'}
        self.item = {'key': 'node1', 'values': ['node1'], 'summary': 'node1'}

    def tearDown(self):
        self.db.close()
        self.temp.cleanup()

    def count(self):
        return self.db.execute('SELECT count(*) FROM outbox').fetchone()[0]

    def test_baseline_silent(self):
        m.reconcile(self.db, self.resource, [self.item], '', False)
        self.assertEqual(self.count(), 0)

    def test_new_repeat_recovery_reappearance(self):
        m.reconcile(self.db, self.resource, [self.item], '', True)
        self.assertEqual(self.count(), 1)
        m.reconcile(self.db, self.resource, [self.item], '', True)
        self.assertEqual(self.count(), 1)
        m.reconcile(self.db, self.resource, [], '', True)
        self.assertEqual(self.count(), 2)
        m.reconcile(self.db, self.resource, [self.item], '', True)
        self.assertEqual(self.count(), 3)

    def test_missing_webhook_keeps_queue(self):
        m.reconcile(self.db, self.resource, [self.item], '', True)
        m.flush_outbox(self.db, '')
        self.assertEqual(self.count(), 1)

    def test_failure_keeps_queue_and_success_removes(self):
        m.reconcile(self.db, self.resource, [self.item], '', True)
        self.db.commit()
        with patch.object(m, 'send_notification', side_effect=RuntimeError('offline')):
            m.flush_outbox(self.db, 'https://example.com')
        self.assertEqual(self.count(), 1)
        with patch.object(m, 'send_notification'):
            m.flush_outbox(self.db, 'https://example.com')
        self.assertEqual(self.count(), 0)

    def test_cycle_failure_preserves_active_state(self):
        m.reconcile(self.db, self.resource, [self.item], '', False)
        self.db.commit()
        with patch.object(m, 'extract_resource', side_effect=RuntimeError('page unavailable')):
            ok = m.run_cycle(None, {'resources': [self.resource]}, self.db, '')
        self.assertFalse(ok)
        self.assertEqual(self.db.execute('SELECT active FROM events').fetchone()[0], 1)
        self.assertEqual(self.count(), 0)

if __name__ == '__main__':
    unittest.main()
