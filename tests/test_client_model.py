"""Tests for model/client.py — Client CRUD operations."""
import pytest

from model.client import Client


@pytest.fixture
def client(company_db):
    return Client(company_db)


class TestAddClient:
    def test_add_basic(self, client):
        cid = client.add_client({"name": "John Doe"})
        assert isinstance(cid, int)
        assert cid > 0

    def test_add_with_details(self, client):
        cid = client.add_client({
            "name": "Jane Smith",
            "company_name": "Smith Co",
            "email": "jane@smith.co.nz",
            "phone": "09-555-0123",
            "city": "Auckland",
            "country": "New Zealand",
        })
        c = client.get_client(cid)
        assert c["name"] == "Jane Smith"
        assert c["email"] == "jane@smith.co.nz"
        assert c["city"] == "Auckland"


class TestGetClient:
    def test_get_by_id(self, client):
        cid = client.add_client({"name": "Test Client"})
        c = client.get_client(cid)
        assert c is not None
        assert c["name"] == "Test Client"

    def test_get_all(self, client):
        client.add_client({"name": "A Client"})
        client.add_client({"name": "B Client"})
        client.add_client({"name": "C Client"})

        all_clients = client.get_all_clients()
        assert len(all_clients) == 3

    def test_get_all_ordered_by_name(self, client):
        client.add_client({"name": "Zebra Co"})
        client.add_client({"name": "Alpha Co"})

        all_clients = client.get_all_clients(order_by="name", order="ASC")
        assert all_clients[0]["name"] == "Alpha Co"
        assert all_clients[1]["name"] == "Zebra Co"

    def test_get_nonexistent(self, client):
        assert client.get_client(9999) is None


class TestSearchClient:
    def test_search_by_name(self, client):
        client.add_client({"name": "John Doe", "email": "john@example.com"})
        client.add_client({"name": "Jane Smith", "email": "jane@example.com"})

        results = client.search_clients("John")
        assert len(results) == 1
        assert results[0]["name"] == "John Doe"

    def test_search_by_email(self, client):
        client.add_client({"name": "Test", "email": "unique@test.com"})
        results = client.search_clients("unique@test")
        assert len(results) == 1

    def test_search_no_results(self, client):
        client.add_client({"name": "Alice"})
        results = client.search_clients("zzzznonexistent")
        assert len(results) == 0


class TestUpdateClient:
    def test_update_name(self, client):
        cid = client.add_client({"name": "Old Name"})
        result = client.update_client(cid, {"name": "New Name"})
        assert result is True

        c = client.get_client(cid)
        assert c["name"] == "New Name"

    def test_update_email(self, client):
        cid = client.add_client({"name": "Test", "email": "old@test.com"})
        client.update_client(cid, {"email": "new@test.com"})

        c = client.get_client(cid)
        assert c["email"] == "new@test.com"


class TestDeleteClient:
    def test_delete_client(self, client):
        cid = client.add_client({"name": "Temporary"})
        result = client.delete_client(cid)
        assert result is True
        assert client.get_client(cid) is None
