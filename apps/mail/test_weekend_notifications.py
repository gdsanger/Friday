"""Tests for weekend email notification suppression."""
from datetime import datetime
from unittest.mock import patch

from django.test import TestCase
from django.utils import timezone

from apps.mail.dispatcher import dispatch, is_email_allowed_now
from apps.mail.models import MailHook


class WeekendNotificationTestCase(TestCase):
    """No notification emails should be sent on Saturday or Sunday."""

    def setUp(self):
        MailHook.objects.create(
            event=MailHook.EVENT_TASK_ASSIGNED,
            is_active=True,
            recipients=['assignee'],
            template_name='task_assigned.html',
            subject_template='Task assigned: {task_title}',
        )

    @patch('apps.mail.tasks.send_hook_mail.delay')
    def test_dispatch_skips_saturday(self, mock_send):
        saturday = timezone.make_aware(datetime(2026, 6, 6, 10, 0))

        with patch('apps.mail.dispatcher.timezone.localtime', return_value=saturday):
            dispatch(
                event=MailHook.EVENT_TASK_ASSIGNED,
                context={'task_title': 'Weekend task'},
                recipients_override=['user@example.com'],
            )

        mock_send.assert_not_called()

    @patch('apps.mail.tasks.send_hook_mail.delay')
    def test_dispatch_skips_sunday(self, mock_send):
        sunday = timezone.make_aware(datetime(2026, 6, 7, 10, 0))

        with patch('apps.mail.dispatcher.timezone.localtime', return_value=sunday):
            dispatch(
                event=MailHook.EVENT_TASK_ASSIGNED,
                context={'task_title': 'Weekend task'},
                recipients_override=['user@example.com'],
            )

        mock_send.assert_not_called()

    @patch('apps.mail.tasks.send_hook_mail.delay')
    def test_dispatch_sends_on_weekday(self, mock_send):
        monday = timezone.make_aware(datetime(2026, 6, 8, 10, 0))

        with patch('apps.mail.dispatcher.timezone.localtime', return_value=monday):
            dispatch(
                event=MailHook.EVENT_TASK_ASSIGNED,
                context={'task_title': 'Weekday task'},
                recipients_override=['user@example.com'],
            )

        mock_send.assert_called_once()

    def test_is_email_allowed_now_weekdays(self):
        for day in range(5):
            dt = timezone.make_aware(datetime(2026, 6, 1 + day, 12, 0))
            with patch('apps.mail.dispatcher.timezone.localtime', return_value=dt):
                self.assertTrue(is_email_allowed_now())

    def test_is_email_allowed_now_weekends(self):
        for day in (5, 6):
            dt = timezone.make_aware(datetime(2026, 6, 6 + (day - 5), 12, 0))
            with patch('apps.mail.dispatcher.timezone.localtime', return_value=dt):
                self.assertFalse(is_email_allowed_now())
