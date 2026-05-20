from pathlib import Path

from django.conf import settings
from django.test import Client, TestCase
from django.urls import reverse

from apps.accounts.models import User
from apps.projects.models import Project, ProjectUserMembership
from apps.tasks.models import Task


class TestIssue70SubtaskVisuals(TestCase):
    def setUp(self):
        self.client = Client()
        self.user = User.objects.create_user(
            username='issue70-user',
            email='issue70@example.com',
            password='testpass123',
        )
        self.client.login(username='issue70-user', password='testpass123')

        self.project = Project.objects.create(
            name='ISSUE-70 Project',
            owner=self.user,
            status=Project.STATUS_ACTIVE,
        )
        ProjectUserMembership.objects.create(
            project=self.project,
            user=self.user,
            role=ProjectUserMembership.ROLE_MANAGER,
        )

        self.parent_task = Task.objects.create(
            title='Parent task for subtask visuals',
            project=self.project,
            created_by=self.user,
            status=Task.STATUS_TODO,
        )
        self.subtask = Task.objects.create(
            title='Subtask that should look different',
            project=self.project,
            created_by=self.user,
            status=Task.STATUS_TODO,
            parent_task=self.parent_task,
        )

    def test_kanban_hides_subtasks_by_default(self):
        response = self.client.get(reverse('kanban:kanban-board'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.parent_task.title)
        self.assertNotContains(response, self.subtask.title)

    def test_kanban_subtask_card_uses_visual_marker_when_enabled(self):
        response = self.client.get(
            reverse('kanban:kanban-board'),
            {'show_subtasks': '1'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.subtask.title)
        self.assertContains(response, 'kanban-card-subtask', count=1)
        self.assertContains(response, 'subtask-indicator')
        self.assertContains(response, self.parent_task.title)

    def test_slide_over_subtask_header_links_to_parent_slide_over(self):
        response = self.client.get(
            reverse('tasks:task-detail', args=[self.subtask.pk]),
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'slide-over-subtask')
        self.assertContains(response, 'subtask-badge')
        self.assertContains(response, reverse('tasks:task-detail', args=[self.parent_task.pk]))
        self.assertContains(response, 'hx-target="#slide-over"')
        self.assertContains(response, reverse('tasks:task-detail-full', args=[self.parent_task.pk]))

    def test_full_view_subtask_header_links_to_parent_full_view(self):
        response = self.client.get(reverse('tasks:task-detail-full', args=[self.subtask.pk]))

        self.assertEqual(response.status_code, 200)
        content = response.content.decode('utf-8')
        self.assertIn('task-full-header-subtask', content)
        self.assertIn('subtask-badge', content)
        self.assertIn(reverse('tasks:task-detail-full', args=[self.parent_task.pk]), content)
        self.assertNotIn(
            f'hx-get="{reverse("tasks:task-detail", args=[self.parent_task.pk])}"',
            content,
        )

    def test_css_defines_subtask_visual_treatments(self):
        css_path = Path(settings.BASE_DIR) / 'static' / 'css' / 'friday.css'

        with css_path.open('r') as css_file:
            css = css_file.read()

        self.assertIn('.kanban-card-subtask', css)
        self.assertIn('background: #f0efe9 !important;', css)
        self.assertIn('background: rgba(255,255,255,0.04) !important;', css)
        self.assertIn('.slide-over-subtask', css)
        self.assertIn('.task-full-header-subtask', css)
