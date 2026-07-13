import unittest
from app import create_app, db, User, Kudos


class KudosTests(unittest.TestCase):
    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SECRET_KEY": "test",
        })
        self.client = self.app.test_client()
        with self.app.app_context():
            self.users = {u.name: u.id for u in db.session.execute(db.select(User)).scalars()}

    def login(self, name):
        return self.client.post("/login", data={"user_id": self.users[name]})

    def test_create_kudos(self):
        self.login("Priya Shah")
        response = self.client.post("/api/kudos", json={
            "recipient_id": self.users["Jordan Lee"], "message": "Great teamwork!"
        })
        self.assertEqual(response.status_code, 201)

    def test_self_kudos_rejected(self):
        self.login("Priya Shah")
        response = self.client.post("/api/kudos", json={
            "recipient_id": self.users["Priya Shah"], "message": "Me!"
        })
        self.assertEqual(response.status_code, 400)

    def test_duplicate_rejected(self):
        self.login("Priya Shah")
        payload = {"recipient_id": self.users["Jordan Lee"], "message": "Excellent work"}
        self.assertEqual(self.client.post("/api/kudos", json=payload).status_code, 201)
        self.assertEqual(self.client.post("/api/kudos", json=payload).status_code, 400)

    def test_hidden_kudos_not_in_feed(self):
        with self.app.app_context():
            db.session.add(Kudos(sender_id=self.users["Priya Shah"], recipient_id=self.users["Jordan Lee"], message="Hidden", is_visible=False))
            db.session.commit()
        self.login("Priya Shah")
        data = self.client.get("/api/kudos").get_json()
        self.assertEqual(data["total"], 0)

    def test_non_admin_cannot_moderate(self):
        with self.app.app_context():
            item = Kudos(sender_id=self.users["Priya Shah"], recipient_id=self.users["Jordan Lee"], message="Visible")
            db.session.add(item)
            db.session.commit()
            item_id = item.id
        self.login("Priya Shah")
        response = self.client.patch(f"/api/admin/kudos/{item_id}/visibility", json={"is_visible": False, "reason": "test"})
        self.assertEqual(response.status_code, 403)


if __name__ == "__main__":
    unittest.main()
