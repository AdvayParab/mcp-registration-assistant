import asyncio
import os
import tempfile
import unittest

# Configure isolated storage before importing modules that instantiate managers.
TEST_STORAGE = tempfile.TemporaryDirectory()
os.environ["REGISTRATION_FILE"] = os.path.join(TEST_STORAGE.name, "registrations.csv")

from fastapi.testclient import TestClient
from api import app
from fastmcp import Client
from main import app as mcp_app


class RegistrationTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_rest_validation_and_persistence(self):
        self.assertEqual(self.client.get("/health").status_code, 200)
        user = {"name": "Demo User", "email": "demo@example.com", "dob": "1990-01-15"}
        self.assertEqual(self.client.post("/add_registration", json=user).status_code, 201)
        duplicate = dict(user, email="DEMO@example.com")
        self.assertEqual(self.client.post("/add_registration", json=duplicate).status_code, 409)
        self.assertEqual(self.client.post("/add_registration", json=dict(user, email="invalid")).status_code, 400)
        self.assertEqual(self.client.post("/add_registration", json=dict(user, dob="2999-01-01")).status_code, 400)
        self.assertEqual(self.client.post("/add_registration", json={"name": "Demo"}).status_code, 422)
        self.assertTrue(any(r["Email"] == user["email"] for r in self.client.get("/get_all_registrations").json()["data"]))

    def test_mcp_handlers(self):
        async def run():
            async with Client(mcp_app) as client:
                tools = await client.list_tools()
                self.assertEqual({t.name for t in tools}, {"add_registration", "get_all_registration"})
                args = {"name": "MCP Demo", "email": "mcp@example.com", "dob": "1995-02-03"}
                result = await client.call_tool("add_registration", args)
                self.assertIn("SUCCESS", result.content[0].text)
                result = await client.call_tool("add_registration", dict(args, email="MCP@example.com"))
                self.assertIn("already registered", result.content[0].text)
                result = await client.call_tool("get_all_registration", {})
                self.assertIn("mcp@example.com", result.content[0].text)
        asyncio.run(run())


if __name__ == "__main__":
    unittest.main()
