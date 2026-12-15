import unittest
from runtime_app.academy import connect
from runtime_app.academy_ledger import initialize, record_verified
from runtime_app.academy_assessment import Outcome
from runtime_app.academy_knowledge import promote, retrieve

class KnowledgeTests(unittest.TestCase):
    def test_only_complete(self):
        db = connect(":memory:")
        self.addCleanup(db.close)
        initialize(db)
        record_verified(db,"bad","j","v",["t"],[Outcome("t","failed")])
        record_verified(db,"good","j","v",["t"],[Outcome("t","passed")])
        for attempt in ("bad","missing"):
            with self.assertRaises(ValueError):
                promote(db,attempt,"python","lesson")
        promote(db,"good","python","lesson")
        self.assertEqual(retrieve(db,"python"),["lesson"])
        self.assertEqual(retrieve(db,"sql"),[])
        with db:
            db.execute("UPDATE academy_knowledge SET lesson='changed'")
        self.assertEqual(retrieve(db,"python"),[])
