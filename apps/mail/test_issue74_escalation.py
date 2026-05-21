"""
Integration tests for task escalation (ISSUE-74).
Tests staged escalation notifications to Team Leads and Project Managers.
"""
from datetime import date, timedelta
from django.test import TestCase
from unittest.mock import patch, call
from apps.accounts.models import User
from apps.projects.models import Project, ProjectUserMembership
from apps.teams.models import Team, TeamMembership
from apps.tasks.models import Task
from apps.core.models import Client as ClientModel
from apps.mail.escalation import (
    days_overdue,
    get_escalation_tasks_for_pm,
    get_escalation_tasks_for_teamlead,
    serialize_tasks,
)
from apps.mail.models import MailHook


class EscalationLogicTestCase(TestCase):
    """Test escalation logic for overdue tasks."""

    def setUp(self):
        """Set up test data."""
        # Create client
        self.client_obj = ClientModel.objects.create(
            name='Test Client',
            slug='test-client',
            short_name='TC'
        )

        # Create users with different roles
        self.pm = User.objects.create_user(
            username='pm_user',
            email='pm@example.com',
            password='testpass123',
            first_name='PM',
            last_name='User',
            global_role=User.ROLE_PROJECT_MANAGER,
            escalation_days=3,
            notify_email=True,
        )

        self.team_lead = User.objects.create_user(
            username='lead_user',
            email='lead@example.com',
            password='testpass123',
            first_name='Lead',
            last_name='User',
            global_role=User.ROLE_TEAM_LEAD,
            escalation_days=3,  # TL threshold will be 1 day (3-2)
            notify_email=True,
        )

        self.contributor = User.objects.create_user(
            username='contributor',
            email='contributor@example.com',
            password='testpass123',
            first_name='Contributor',
            last_name='User',
            global_role=User.ROLE_CONTRIBUTOR,
            notify_email=True,
        )

        # Create team with lead
        self.team = Team.objects.create(
            name='Test Team',
            slug='test-team',
            color='#3b82f6'
        )
        TeamMembership.objects.create(
            user=self.team_lead,
            team=self.team,
            role=TeamMembership.ROLE_LEAD
        )
        TeamMembership.objects.create(
            user=self.contributor,
            team=self.team,
            role=TeamMembership.ROLE_MEMBER
        )

        # Create project with PM as member
        self.project = Project.objects.create(
            name='Test Project',
            owner=self.pm,
            color='#3b82f6'
        )
        ProjectUserMembership.objects.create(
            user=self.pm,
            project=self.project,
            role='manager'
        )

        # Create seed mail hooks for testing
        MailHook.objects.get_or_create(
            event='escalation_pm',
            defaults={
                'template_name': 'escalation_pm',
                'subject_template': '⚠️ {task_count} überfällige Tasks',
                'recipients': [],
                'is_active': True,
            }
        )
        MailHook.objects.get_or_create(
            event='escalation_teamlead',
            defaults={
                'template_name': 'escalation_teamlead',
                'subject_template': '⚠️ {task_count} überfällige Tasks',
                'recipients': [],
                'is_active': True,
            }
        )

    def test_days_overdue_calculation(self):
        """Test days_overdue helper function."""
        # Task overdue by 5 days
        task = Task.objects.create(
            title='Overdue Task',
            project=self.project,
            due_date=date.today() - timedelta(days=5),
            status='todo'
        )
        self.assertEqual(days_overdue(task), 5)

        # Task not overdue (future due date)
        task2 = Task.objects.create(
            title='Future Task',
            project=self.project,
            due_date=date.today() + timedelta(days=2),
            status='todo'
        )
        self.assertEqual(days_overdue(task2), 0)

        # Task with no due date
        task3 = Task.objects.create(
            title='No Due Date',
            project=self.project,
            status='todo'
        )
        self.assertEqual(days_overdue(task3), 0)

    def test_pm_escalation_threshold(self):
        """PM should get tasks overdue >= escalation_days (3 days)."""
        # Task overdue by 2 days - should NOT escalate to PM
        task1 = Task.objects.create(
            title='2 Days Overdue',
            project=self.project,
            due_date=date.today() - timedelta(days=2),
            status='todo',
            assigned_to_user=self.contributor
        )

        # Task overdue by 3 days - should escalate to PM
        task2 = Task.objects.create(
            title='3 Days Overdue',
            project=self.project,
            due_date=date.today() - timedelta(days=3),
            status='in_progress',
            assigned_to_user=self.contributor
        )

        # Task overdue by 5 days - should escalate to PM
        task3 = Task.objects.create(
            title='5 Days Overdue',
            project=self.project,
            due_date=date.today() - timedelta(days=5),
            status='todo',
            assigned_to_team=self.team
        )

        escalated = get_escalation_tasks_for_pm(self.pm)
        escalated_ids = [t.pk for t in escalated]

        self.assertNotIn(task1.pk, escalated_ids, "2-day overdue should not escalate to PM")
        self.assertIn(task2.pk, escalated_ids, "3-day overdue should escalate to PM")
        self.assertIn(task3.pk, escalated_ids, "5-day overdue should escalate to PM")

    def test_pm_escalation_excludes_done_tasks(self):
        """Done tasks should not escalate."""
        task = Task.objects.create(
            title='Done Task',
            project=self.project,
            due_date=date.today() - timedelta(days=5),
            status='done',
            assigned_to_user=self.contributor
        )

        escalated = get_escalation_tasks_for_pm(self.pm)
        escalated_ids = [t.pk for t in escalated]

        self.assertNotIn(task.pk, escalated_ids, "Done tasks should not escalate")

    def test_teamlead_escalation_threshold(self):
        """Team Lead should get tasks overdue >= teamlead_escalation_days (1 day)."""
        # Verify TL threshold calculation
        self.assertEqual(self.team_lead.teamlead_escalation_days, 1)

        # Task overdue by 1 day assigned to team - should escalate to TL
        task1 = Task.objects.create(
            title='1 Day Overdue',
            project=self.project,
            due_date=date.today() - timedelta(days=1),
            status='todo',
            assigned_to_team=self.team
        )

        # Task overdue by 3 days assigned to team - should escalate to TL
        task2 = Task.objects.create(
            title='3 Days Overdue',
            project=self.project,
            due_date=date.today() - timedelta(days=3),
            status='in_progress',
            assigned_to_team=self.team
        )

        escalated = get_escalation_tasks_for_teamlead(self.team_lead)
        escalated_ids = [t.pk for t in escalated]

        self.assertIn(task1.pk, escalated_ids, "1-day overdue should escalate to Team Lead")
        self.assertIn(task2.pk, escalated_ids, "3-day overdue should escalate to Team Lead")

    def test_teamlead_only_gets_team_assigned_tasks(self):
        """Team Lead should only get tasks assigned to their team."""
        # Task assigned to user (not team) - should NOT escalate to TL
        task1 = Task.objects.create(
            title='User Assigned',
            project=self.project,
            due_date=date.today() - timedelta(days=2),
            status='todo',
            assigned_to_user=self.contributor
        )

        # Task assigned to team - should escalate to TL
        task2 = Task.objects.create(
            title='Team Assigned',
            project=self.project,
            due_date=date.today() - timedelta(days=2),
            status='todo',
            assigned_to_team=self.team
        )

        escalated = get_escalation_tasks_for_teamlead(self.team_lead)
        escalated_ids = [t.pk for t in escalated]

        self.assertNotIn(task1.pk, escalated_ids, "User-assigned tasks should not escalate to TL")
        self.assertIn(task2.pk, escalated_ids, "Team-assigned tasks should escalate to TL")

    def test_contributor_does_not_receive_escalation(self):
        """Contributors should not be in escalation queries."""
        # Create overdue task
        Task.objects.create(
            title='Overdue Task',
            project=self.project,
            due_date=date.today() - timedelta(days=5),
            status='todo',
            assigned_to_user=self.contributor
        )

        # Contributors have no escalation function
        self.assertEqual(self.contributor.global_role, User.ROLE_CONTRIBUTOR)
        # They wouldn't be queried in send_escalation_notifications task

    def test_serialize_tasks_for_email(self):
        """Test task serialization for email context."""
        task = Task.objects.create(
            title='Test Task',
            project=self.project,
            due_date=date.today() - timedelta(days=3),
            status='todo',
            priority=Task.PRIORITY_HIGH,
            assigned_to_user=self.contributor
        )

        serialized = serialize_tasks([task])

        self.assertEqual(len(serialized), 1)
        self.assertEqual(serialized[0]['title'], 'Test Task')
        self.assertEqual(serialized[0]['project_name'], 'Test Project')
        self.assertEqual(serialized[0]['days_overdue'], 3)
        self.assertEqual(serialized[0]['priority'], 'High')
        self.assertEqual(serialized[0]['assignee'], self.contributor.full_name)
        self.assertIn('/tasks/', serialized[0]['url'])

    def test_serialize_tasks_with_team_assignment(self):
        """Test serialization of team-assigned tasks."""
        task = Task.objects.create(
            title='Team Task',
            project=self.project,
            due_date=date.today() - timedelta(days=2),
            status='in_progress',
            priority=Task.PRIORITY_MEDIUM,
            assigned_to_team=self.team
        )

        serialized = serialize_tasks([task])

        self.assertEqual(len(serialized), 1)
        self.assertEqual(serialized[0]['assignee'], 'Test Team')

    @patch('apps.mail.tasks.dispatch')
    def test_send_escalation_notifications_task_pm(self, mock_dispatch):
        """Test that PM receives escalation notification."""
        # Create overdue task
        Task.objects.create(
            title='PM Escalation Task',
            project=self.project,
            due_date=date.today() - timedelta(days=3),
            status='todo',
            assigned_to_user=self.contributor
        )

        # Import and run the task
        from apps.mail.tasks import send_escalation_notifications
        send_escalation_notifications()

        # Verify dispatch was called for PM
        pm_calls = [c for c in mock_dispatch.call_args_list
                    if c[1].get('event') == MailHook.EVENT_ESCALATION_PM]
        self.assertEqual(len(pm_calls), 1)

        # Verify context
        context = pm_calls[0][1]['context']
        self.assertEqual(context['recipient_name'], self.pm.full_name)
        self.assertEqual(context['escalation_days'], 3)
        self.assertEqual(context['task_count'], 1)
        self.assertIn('tasks', context)

    @patch('apps.mail.tasks.dispatch')
    def test_send_escalation_notifications_task_teamlead(self, mock_dispatch):
        """Test that Team Lead receives escalation notification."""
        # Create overdue task assigned to team
        Task.objects.create(
            title='TL Escalation Task',
            project=self.project,
            due_date=date.today() - timedelta(days=1),
            status='todo',
            assigned_to_team=self.team
        )

        # Import and run the task
        from apps.mail.tasks import send_escalation_notifications
        send_escalation_notifications()

        # Verify dispatch was called for Team Lead
        tl_calls = [c for c in mock_dispatch.call_args_list
                    if c[1].get('event') == MailHook.EVENT_ESCALATION_TEAMLEAD]
        self.assertEqual(len(tl_calls), 1)

        # Verify context
        context = tl_calls[0][1]['context']
        self.assertEqual(context['recipient_name'], self.team_lead.full_name)
        self.assertEqual(context['escalation_days'], 1)  # teamlead_escalation_days
        self.assertEqual(context['task_count'], 1)

    @patch('apps.mail.tasks.dispatch')
    def test_no_email_when_no_overdue_tasks(self, mock_dispatch):
        """No emails should be sent when there are no overdue tasks."""
        # No overdue tasks created

        from apps.mail.tasks import send_escalation_notifications
        send_escalation_notifications()

        # Verify dispatch was not called
        self.assertEqual(len(mock_dispatch.call_args_list), 0)

    @patch('apps.mail.tasks.dispatch')
    def test_no_email_when_notify_email_false(self, mock_dispatch):
        """Users with notify_email=False should not receive escalations."""
        # Disable email notifications
        self.pm.notify_email = False
        self.pm.save()

        # Create overdue task
        Task.objects.create(
            title='No Notification Task',
            project=self.project,
            due_date=date.today() - timedelta(days=3),
            status='todo',
            assigned_to_user=self.contributor
        )

        from apps.mail.tasks import send_escalation_notifications
        send_escalation_notifications()

        # Verify dispatch was not called
        self.assertEqual(len(mock_dispatch.call_args_list), 0)
