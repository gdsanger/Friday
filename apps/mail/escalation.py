"""
Escalation logic for overdue tasks.
Handles staged escalation to Team Leads and Project Managers.
"""
from datetime import date, timedelta
from django.contrib.auth import get_user_model


def days_overdue(task) -> int:
    """Wie viele Tage ist ein Task überfällig?"""
    if not task.due_date:
        return 0
    return max(0, (date.today() - task.due_date).days)


def get_escalation_tasks_for_pm(pm_user) -> list:
    """
    Tasks die für diesen PM eskaliert werden.
    Bedingung:
    - Task ist in einem Projekt wo PM Mitglied ist
    - Task ist >= escalation_days überfällig
    - Task ist nicht erledigt
    """
    from apps.tasks.models import Task
    from django.db.models import Q

    threshold = date.today() - timedelta(days=pm_user.escalation_days)

    return list(Task.objects.filter(
        Q(project__user_members=pm_user) |
        Q(project__team_members__memberships__user=pm_user),
        due_date__lte=threshold,
    ).exclude(
        status='done'
    ).select_related(
        'project', 'assigned_to_user', 'assigned_to_team'
    ).distinct().order_by('due_date'))


def get_escalation_tasks_for_teamlead(lead_user) -> list:
    """
    Tasks die für diesen Team Lead eskaliert werden.
    Bedingung:
    - Task ist einem Team zugewiesen das dieser User leitet
    - Task ist >= teamlead_escalation_days überfällig
    - Task ist nicht erledigt
    """
    from apps.tasks.models import Task

    threshold = date.today() - timedelta(
        days=lead_user.teamlead_escalation_days
    )

    led_team_ids = lead_user.team_memberships.filter(
        role='lead'
    ).values_list('team_id', flat=True)

    return list(Task.objects.filter(
        assigned_to_team_id__in=led_team_ids,
        due_date__lte=threshold,
    ).exclude(
        status='done'
    ).select_related(
        'project', 'assigned_to_user', 'assigned_to_team'
    ).order_by('due_date'))


def serialize_tasks(tasks) -> list:
    """Tasks für den Mail-Kontext serialisieren."""
    from django.conf import settings
    return [
        {
            'title':        t.title,
            'project_name': t.project.name if t.project else '',
            'due_date':     t.due_date.strftime('%d.%m.%Y') if t.due_date else '',
            'days_overdue': days_overdue(t),
            'assignee':     (t.assigned_to_user.full_name
                             if t.assigned_to_user
                             else t.assigned_to_team.name
                             if t.assigned_to_team else '—'),
            'url':          f'{settings.SITE_URL}/tasks/{t.pk}/',
            'priority':     t.get_priority_display(),
            'project_color': t.project.color if t.project else '#6b7280',
        }
        for t in tasks
    ]
