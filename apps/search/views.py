"""
Search views for Friday project.
"""
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import View
from django.shortcuts import render
from apps.search.service import WeaviateService


class GlobalSearchView(LoginRequiredMixin, View):
    """
    HTMX — Globale Suche via Weaviate.
    GET /search/global/?q=suchbegriff
    Gibt Suchergebnis-Partial zurück.
    """
    def get(self, request):
        q = request.GET.get('q', '').strip()

        if not q or len(q) < 2:
            return render(request,
                'search/partials/results_empty.html', {})

        results = WeaviateService.search(query=q, limit=10)

        return render(request, 'search/partials/results.html', {
            'results': results,
            'query':   q,
        })
