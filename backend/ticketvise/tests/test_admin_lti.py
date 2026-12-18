"""
Test admin LTI deployment API
-------------------------------
Tests the admin overview of a single LTI deployment (``/api/admin/lti/<id>``),
including that the number of database queries does not grow with the number of inboxes.
"""
import datetime

from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APIClient

from ticketvise.models.lti import LTIClient, LTIDeployment, LTIDomain
from ticketvise.models.user import Role, User, UserInbox
from ticketvise.tests.utils import create_inbox, create_ticket, random_email, random_string


def create_user():
    """Create a user without a password: hashing passwords makes these tests needlessly slow."""
    return User.objects.create(username=random_string(12), email=random_email())


class AdminLTIDeploymentApiTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.admin = User.objects.create(username="admin", email="admin@test.nl", is_superuser=True, is_staff=True)
        self.client.force_authenticate(self.admin)

        domain = LTIDomain.objects.create(domain="canvas.test")
        self.lti_client = LTIClient.objects.create(domain_id=domain, client_id="1", name="Canvas",
                                                   auth_login_url="https://canvas.test/login",
                                                   auth_token_url="https://canvas.test/token")
        self.shared_user = create_user()

    def create_deployment(self, number_of_inboxes, deployment_id):
        """
        Create a deployment with ``number_of_inboxes`` inboxes. Every inbox gets a manager, two guests, the shared
        user and two tickets. Memberships of even inboxes are dated 2024, those of odd inboxes 2025.
        """
        deployment = LTIDeployment.objects.create(client_id=self.lti_client, deployment_id=deployment_id,
                                                  name=f"Deployment {deployment_id}")
        coordinators = {}

        for i in range(number_of_inboxes):
            inbox = create_inbox()
            inbox.deployment_id = deployment
            inbox.save()

            manager = create_user()
            manager.add_inbox(inbox, Role.MANAGER)
            guests = [create_user(), create_user()]
            for guest in guests:
                guest.add_inbox(inbox)
            self.shared_user.add_inbox(inbox)

            # A manager that joined later must not be shown as coordinator.
            later_manager = create_user()
            later_manager.add_inbox(inbox, Role.MANAGER)
            User.objects.filter(pk=later_manager.pk).update(date_created=timezone.now() + datetime.timedelta(days=1))

            for _ in range(2):
                create_ticket(author=guests[0], inbox=inbox)

            if i == 0:
                # An explicitly chosen visible coordinator takes precedence over the managers.
                inbox.visible_coordinator = guests[1]
                inbox.save()
                coordinators[inbox.id] = guests[1].username
            else:
                coordinators[inbox.id] = manager.username

            year = 2024 if i % 2 == 0 else 2025
            UserInbox.objects.filter(inbox=inbox).update(
                date_created=datetime.datetime(year, 6, 1, 12, tzinfo=datetime.timezone.utc))

        return deployment, coordinators

    def get_deployment(self, deployment):
        with CaptureQueriesContext(connection) as queries:
            response = self.client.get(f"/api/admin/lti/{deployment.id}")
        self.assertEqual(response.status_code, 200)
        return response.json(), len(queries)

    def test_deployment_contents(self):
        deployment, coordinators = self.create_deployment(5, "small")
        # Inboxes outside the deployment must not be counted.
        self.create_deployment(2, "other")
        create_ticket(inbox=create_inbox())

        data, _ = self.get_deployment(deployment)

        self.assertEqual(data["name"], "Deployment small")
        self.assertEqual(len(data["inboxes"]), 5)
        self.assertEqual({inbox["id"]: inbox["coordinator"]["username"] for inbox in data["inboxes"]}, coordinators)

        dates = [inbox["date_created"] for inbox in data["inboxes"]]
        self.assertEqual(dates, sorted(dates, reverse=True))

        stats = data["statistics"]
        self.assertEqual(stats["tickets"], 10)
        # 4 distinct users per inbox (manager, later manager, 2 guests) plus the user shared by all inboxes.
        self.assertEqual(stats["users"], 5 * 4 + 1)
        # 5 memberships per inbox: inboxes 0, 2, 4 in 2024 and 1, 3 in 2025.
        self.assertEqual(stats["usersPerYear"], {"labels": [2024, 2025], "data": [15, 10]})

    def test_empty_deployment(self):
        deployment, _ = self.create_deployment(0, "empty")

        data, _ = self.get_deployment(deployment)

        self.assertEqual(data["inboxes"], [])
        self.assertEqual(data["statistics"], {"tickets": 0, "users": 0, "usersPerYear": {"labels": [], "data": []}})

    def test_inbox_without_coordinator(self):
        deployment, _ = self.create_deployment(0, "no-coordinator")
        inbox = create_inbox()
        inbox.deployment_id = deployment
        inbox.save()
        create_user().add_inbox(inbox)

        data, _ = self.get_deployment(deployment)

        # The frontend reads coordinator.first_name directly, so the coordinator must be an object.
        self.assertEqual(data["inboxes"][0]["coordinator"]["first_name"], "")

    def test_query_count_does_not_grow_with_inboxes(self):
        small, _ = self.create_deployment(3, "small")
        large, _ = self.create_deployment(15, "large")

        _, small_queries = self.get_deployment(small)
        _, large_queries = self.get_deployment(large)

        self.assertEqual(small_queries, large_queries)
