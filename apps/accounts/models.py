"""
Custom User model for Friday project.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Extended Django User model."""

    avatar = models.ImageField(upload_to='avatars/', blank=True)
    display_name = models.CharField(max_length=100, blank=True)
    job_title = models.CharField(max_length=100, blank=True)
    phone = models.CharField(max_length=30, blank=True)

    # Azure Entra ID / SSO
    azure_oid = models.CharField(max_length=100, blank=True, db_index=True)  # object ID from token
    azure_upn = models.EmailField(blank=True)  # UserPrincipalName

    # Preferences
    notify_email = models.BooleanField(default=True)
    notify_inapp = models.BooleanField(default=True)
    timezone = models.CharField(max_length=50, default='Europe/Berlin')

    # Portal access
    is_portal_user = models.BooleanField(
        default=False,
        help_text='Portal users have limited access and are not shown in assignee dropdowns'
    )
    portal_client = models.ForeignKey(
        'core.Client',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='portal_users',
        help_text='Client/Mandant assignment for portal users'
    )

    # Global role
    ROLE_PROJECT_MANAGER = 'project_manager'
    ROLE_TEAM_LEAD       = 'team_lead'
    ROLE_CONTRIBUTOR     = 'contributor'

    GLOBAL_ROLE_CHOICES = [
        (ROLE_PROJECT_MANAGER, 'Projektmanager'),
        (ROLE_TEAM_LEAD,       'Team Lead'),
        (ROLE_CONTRIBUTOR,     'Mitarbeiter'),
    ]

    global_role = models.CharField(
        max_length=30,
        choices=GLOBAL_ROLE_CHOICES,
        default=ROLE_CONTRIBUTOR,
        help_text='Globale Rolle des Users im System.',
    )

    # Escalation threshold (relevant for PM and Team Lead)
    escalation_days = models.PositiveSmallIntegerField(
        default=3,
        help_text='Nach wie vielen Tagen Überfälligkeit eine '
                  'Eskalations-Mail gesendet wird.'
    )

    class Meta:
        verbose_name = 'User'
        verbose_name_plural = 'Users'

    def __str__(self):
        return self.full_name

    @property
    def full_name(self):
        """Return display name, full name, or username."""
        return self.display_name or self.get_full_name() or self.username

    @property
    def teams(self):
        """Get all teams this user belongs to."""
        from apps.teams.models import Team
        return Team.objects.filter(memberships__user=self, is_active=True)

    @property
    def initials(self):
        """Return user initials from their name."""
        parts = self.full_name.split()
        return ''.join(p[0].upper() for p in parts[:2]) if parts else '?'

    @property
    def is_project_manager(self):
        """Check if user has project manager role."""
        return self.global_role == self.ROLE_PROJECT_MANAGER

    @property
    def is_team_lead(self):
        """Check if user has team lead role."""
        return self.global_role == self.ROLE_TEAM_LEAD

    @property
    def is_contributor(self):
        """Check if user has contributor role."""
        return self.global_role == self.ROLE_CONTRIBUTOR

    @property
    def teamlead_escalation_days(self):
        """TL-Schwelle = PM-Schwelle - 2, minimum 1."""
        return max(1, self.escalation_days - 2)

    @property
    def has_management_role(self):
        """True wenn PM oder Team Lead."""
        return self.global_role in (
            self.ROLE_PROJECT_MANAGER,
            self.ROLE_TEAM_LEAD,
        )
