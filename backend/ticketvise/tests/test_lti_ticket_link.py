"""
Test LTI ticket links
-------------------------------
Tests the links in email notifications that open a ticket through the LMS (Canvas), and the
LTI 1.3 launch handling that stores the LMS course and redirects to the requested ticket.
"""
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit

from django.template.loader import render_to_string
from django.test import TestCase
from rest_framework.test import APIClient

from ticketvise import settings
from ticketvise.models.inbox import Inbox
from ticketvise.models.notification.comment import CommentNotification
from ticketvise.models.comment import Comment
from ticketvise.models.ticket import Ticket
from ticketvise.models.user import User, Role
from ticketvise.views.lti.lms import get_lms_course, strip_query

CONTEXT_ID = "2734dde21bed2288f65c7513a78f1653415da235"
RETURN_URL = "https://canvas.example.edu/courses/4321/external_content/success/external_tool_redirect"


def launch_data(target_link_uri=f"{settings.LTI_HOST}/lti/launch", return_url=RETURN_URL, custom_course_id=None):
    data = {
        "sub": "lti13-user-id",
        "name": "Test Teacher",
        "given_name": "Test",
        "family_name": "Teacher",
        "email": "teacher@ticketvise.com",
        "picture": "https://canvas.example.edu/avatar.png",
        "https://purl.imsglobal.org/spec/lti/claim/lti1p1": {"user_id": "lti11-user-id"},
        "https://purl.imsglobal.org/spec/lti/claim/lis": {"person_sourcedid": "teacher"},
        "https://purl.imsglobal.org/spec/lti/claim/context": {
            "id": CONTEXT_ID, "label": "TST", "title": "Test course",
        },
        "https://purl.imsglobal.org/spec/lti/claim/deployment_id": "deployment",
        "https://purl.imsglobal.org/spec/lti/claim/custom": {"section_ids": "1"},
        "https://purl.imsglobal.org/spec/lti/claim/target_link_uri": target_link_uri,
    }
    if return_url:
        data["https://purl.imsglobal.org/spec/lti/claim/launch_presentation"] = {"return_url": return_url}
    if custom_course_id:
        data["https://purl.imsglobal.org/spec/lti/claim/custom"]["course_id"] = custom_course_id
    return data


def mock_message_launch(data, teacher=True):
    message_launch = MagicMock()
    message_launch.validate.return_value = True
    message_launch.get_launch_data.return_value = data
    message_launch.check_teacher_access.return_value = teacher
    message_launch.check_teaching_assistant_access.return_value = False
    message_launch.has_nrps.return_value = False
    return message_launch


class LmsCourseTestCase(TestCase):
    def test_course_from_return_url(self):
        self.assertEqual(get_lms_course(RETURN_URL), ("https://canvas.example.edu", "4321"))

    def test_course_from_course_return_url(self):
        self.assertEqual(get_lms_course("https://canvas.example.edu/courses/889"), ("https://canvas.example.edu", "889"))

    def test_course_id_fallback_to_custom_field(self):
        self.assertEqual(get_lms_course("https://canvas.example.edu/accounts/1", "99"),
                         ("https://canvas.example.edu", "99"))

    def test_unsubstituted_custom_field_is_ignored(self):
        self.assertEqual(get_lms_course(None, "$Canvas.course.id"), (None, None))

    def test_strip_query(self):
        self.assertEqual(strip_query("https://tv.example.com/lti/launch?ticket=5"), "https://tv.example.com/lti/launch")


class TicketLmsUrlTestCase(TestCase):
    def setUp(self):
        self.inbox = Inbox.objects.create(name="Test course")
        self.student = User.objects.create_user(username="student", email="student@ticketvise.com",
                                                password="test12345")
        self.student.add_inbox(self.inbox)
        self.teacher = User.objects.create_user(username="teacher", email="teacher@ticketvise.com",
                                                password="test12345")
        self.teacher.add_inbox(self.inbox, Role.MANAGER)
        self.ticket = Ticket.objects.create(author=self.student, title="Question", inbox=self.inbox,
                                            content="Content")

    def set_lms_course(self):
        self.inbox.lms_base_url = "https://canvas.example.edu"
        self.inbox.lms_course_id = "4321"
        self.inbox.save()
        self.ticket.refresh_from_db()

    def test_no_url_without_lms_course(self):
        self.assertIsNone(self.ticket.get_lms_url())

    def test_url_opens_ticket_through_canvas(self):
        self.set_lms_course()
        url = urlsplit(self.ticket.get_lms_url())

        self.assertEqual(f"{url.scheme}://{url.netloc}{url.path}",
                         "https://canvas.example.edu/courses/4321/external_tools/retrieve")
        self.assertEqual(parse_qs(url.query)["url"], [f"{settings.LTI_HOST}/lti/launch?ticket={self.ticket.id}"])

    def test_notification_email_contains_url(self):
        self.set_lms_course()
        comment = Comment.objects.create(ticket=self.ticket, author=self.student, content="Reply", is_reply=True)
        notification = CommentNotification.objects.create(comment=comment, receiver=self.teacher)

        with patch("ticketvise.models.notification.send_mail_template") as send_mail_template:
            notification.send_mail()

        context = send_mail_template.call_args.args[5]
        self.assertEqual(context["url"], self.ticket.get_lms_url())

    def test_email_template_button(self):
        context = {"title": "Title", "ticket": self.ticket, "comments": []}

        html = render_to_string("email/comments.html", {**context, "url": "https://canvas.example.edu/x?a=1&b=2"})
        self.assertIn('href="https://canvas.example.edu/x?a=1&amp;b=2"', html)
        self.assertIn("View ticket", html)

        html = render_to_string("email/comments.html", {**context, "url": None})
        self.assertNotIn("View ticket", html)


@patch("ticketvise.views.lti.DjangoMessageLaunch")
class LtiLaunchTicketRedirectTestCase(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.inbox = Inbox.objects.create(name="Test course", lti_context_id=CONTEXT_ID, lti_context_label="TST")
        self.student = User.objects.create_user(username="student", email="student@ticketvise.com",
                                                password="test12345")
        self.ticket = Ticket.objects.create(author=self.student, title="Question", inbox=self.inbox,
                                            content="Content")

        other_inbox = Inbox.objects.create(name="Other course")
        self.other_ticket = Ticket.objects.create(author=self.student, title="Other", inbox=other_inbox,
                                                  content="Content")

    def launch(self, message_launch_class, data):
        message_launch_class.return_value = mock_message_launch(data)
        return self.client.post("/lti/launch")

    def test_launch_stores_lms_course(self, message_launch_class):
        response = self.launch(message_launch_class, launch_data())

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(f"/inboxes/{self.inbox.id}/overview?token="))
        self.inbox.refresh_from_db()
        self.assertEqual(self.inbox.lms_base_url, "https://canvas.example.edu")
        self.assertEqual(self.inbox.lms_course_id, "4321")

    def test_launch_redirects_to_ticket(self, message_launch_class):
        data = launch_data(target_link_uri=f"{settings.LTI_HOST}/lti/launch?ticket={self.ticket.id}")
        response = self.launch(message_launch_class, data)

        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(
            f"/inboxes/{self.inbox.id}/tickets/{self.ticket.ticket_inbox_id}?token="))

    def test_launch_ignores_ticket_of_other_inbox(self, message_launch_class):
        data = launch_data(target_link_uri=f"{settings.LTI_HOST}/lti/launch?ticket={self.other_ticket.id}")
        response = self.launch(message_launch_class, data)

        self.assertTrue(response.url.startswith(f"/inboxes/{self.inbox.id}/overview?token="))

    def test_launch_ignores_invalid_ticket(self, message_launch_class):
        data = launch_data(target_link_uri=f"{settings.LTI_HOST}/lti/launch?ticket=abc")
        response = self.launch(message_launch_class, data)

        self.assertTrue(response.url.startswith(f"/inboxes/{self.inbox.id}/overview?token="))
