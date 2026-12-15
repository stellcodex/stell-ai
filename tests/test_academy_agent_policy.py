import unittest
from runtime_app.academy_agent_policy import Grant, authorize

class AgentPolicyTests(unittest.TestCase):
    def test_scope(self):
        grant = Grant("t", "p", "a", frozenset({"research.read", "production.deploy", "agent.grant"}), 100)
        self.assertTrue(authorize(grant, "t", "p", "a", "research.read", 99))
        for args in [
            ("other","p","a","research.read",99),
            ("t","other","a","research.read",99),
            ("t","p","other","research.read",99),
            ("t","p","a","research.read",100),
            ("t","p","a","production.deploy",99),
            ("t","p","a","agent.grant",99),
            ("t","p","a","social.publish",99),
            ("t","p","a","research.read",float("nan"))]:
            self.assertFalse(authorize(grant,*args))
        self.assertFalse(authorize(None,"t","p","a","research.read",99))
