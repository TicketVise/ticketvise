"""
Helpers to remember the LMS (Canvas) course of an inbox and to open a specific ticket through an
LTI 1.3 launch.

Links in email notifications point to Canvas' ``/courses/<id>/external_tools/retrieve?url=<launch url>``
endpoint. Canvas then performs a regular LTI launch to ``<launch url>``, which carries a ``ticket``
query parameter; the launch views redirect to that ticket after logging the user in.
"""
import re
from urllib.parse import urlsplit, urlunsplit

from ticketvise.models.inbox import Inbox
from ticketvise.models.ticket import Ticket


def strip_query(url):
    parts = urlsplit(url)
    return urlunsplit((parts.scheme, parts.netloc, parts.path, "", ""))


def get_lms_course(return_url, custom_course_id=None):
    """
    Determine the base URL and course id of the LMS course.

    The base URL is taken from the launch presentation return URL, which Canvas sets to a page of
    the course (https://<host>/courses/<id>/...). The course id is taken from the same URL, with
    the custom ``course_id`` field ($Canvas.course.id) as fallback.

    :return: Tuple (base_url, course_id), either can be ``None``.
    """
    base_url, course_id = None, None

    if return_url:
        parts = urlsplit(return_url)
        if parts.scheme in ("http", "https") and parts.netloc:
            base_url = f"{parts.scheme}://{parts.netloc}"
            match = re.match(r"^/courses/(\d+)(/|$)", parts.path)
            if match:
                course_id = match.group(1)

    if not course_id and custom_course_id is not None and str(custom_course_id).isdigit():
        course_id = str(custom_course_id)

    return base_url, course_id


def update_inbox_lms_course(inbox: Inbox, return_url, custom_course_id=None):
    """
    Store the LMS course on the inbox, if it changed.
    """
    base_url, course_id = get_lms_course(return_url, custom_course_id)
    if not base_url or not course_id:
        return

    if (inbox.lms_base_url, inbox.lms_course_id) != (base_url, course_id):
        inbox.lms_base_url = base_url
        inbox.lms_course_id = course_id
        inbox.save(update_fields=["lms_base_url", "lms_course_id"])


def get_inbox_ticket(inbox: Inbox, ticket_id):
    """
    Return the ticket with the given id if it belongs to the inbox, otherwise ``None``.
    """
    if not ticket_id or not str(ticket_id).isdigit():
        return None

    return Ticket.objects.filter(id=int(ticket_id), inbox=inbox).first()
