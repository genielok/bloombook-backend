import unittest
from unittest.mock import patch

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.demo import is_demo_admin, reset_demo_data
from app.models import Salon, SalonAvailability, Service, Staff
from app.models.user import User, UserRole


class DemoModeTests(unittest.TestCase):
    def make_user(self, email: str, role: str = UserRole.admin.value) -> User:
        return User(
            email=email,
            password_hash="unused",
            name="Test user",
            role=role,
        )

    def test_demo_admin_email_match_is_case_insensitive(self):
        with patch("app.demo.settings.demo_admin_email", "demo@example.com"):
            self.assertTrue(is_demo_admin(self.make_user("DEMO@example.com")))

    def test_client_with_demo_email_is_not_demo_admin(self):
        with patch("app.demo.settings.demo_admin_email", "demo@example.com"):
            self.assertFalse(
                is_demo_admin(
                    self.make_user("demo@example.com", UserRole.client.value)
                )
            )

    def test_empty_setting_disables_demo_mode(self):
        with patch("app.demo.settings.demo_admin_email", ""):
            self.assertFalse(is_demo_admin(self.make_user("demo@example.com")))

    def test_reset_restores_demo_studio_children(self):
        engine = create_engine("sqlite:///:memory:")
        Base.metadata.create_all(engine)
        session = sessionmaker(bind=engine)()
        try:
            user = self.make_user("demo@example.com")
            salon = Salon(
                name="Changed studio",
                category="spa",
                city="Berlin",
                address="Changed address",
                owner=user,
            )
            session.add(salon)
            session.commit()

            with patch("app.demo.settings.demo_admin_email", "demo@example.com"):
                reset_demo_data(session)

            self.assertEqual(salon.name, "Bloom & Glow Studio")
            self.assertEqual(
                session.query(Service).filter_by(salon_id=salon.id).count(), 3
            )
            self.assertEqual(
                session.query(Staff).filter_by(salon_id=salon.id).count(), 2
            )
            self.assertEqual(
                session.query(SalonAvailability)
                .filter_by(salon_id=salon.id)
                .count(),
                7,
            )
        finally:
            session.close()
            engine.dispose()


if __name__ == "__main__":
    unittest.main()
