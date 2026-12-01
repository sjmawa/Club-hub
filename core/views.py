from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.views import View
from django.views.generic import TemplateView
from events.models import Event
from clubs.models import Club

User = get_user_model()


class HomeView(TemplateView):
    template_name = 'home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['events'] = Event.objects.all().order_by('-date')[:3]
        context['clubs'] = Club.objects.all()[:3]
        return context


class SearchView(TemplateView):
    template_name = 'search_results.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get('q', '')
        clubs = Club.objects.none()
        events = Event.objects.none()

        if query:
            clubs = Club.objects.filter(
                Q(name__icontains=query) | Q(description__icontains=query)
            )
            events = Event.objects.filter(
                Q(title__icontains=query) | Q(description__icontains=query)
            )

        context.update({
            'query': query,
            'clubs': clubs,
            'events': events,
        })
        return context


class UserListView(LoginRequiredMixin, UserPassesTestMixin, View):
    template_name = 'user_list.html'

    def test_func(self):
        return self.request.user.is_superuser

    def get(self, request):
        users = User.objects.all().order_by("username")
        return render(request, self.template_name, {"users": users})

    def post(self, request):
        user_id = request.POST.get("user_id")
        user = get_object_or_404(User, id=user_id)
        action = request.POST.get("action")

        if action == "make":
            user.is_staff = True
            user.save()
            messages.success(request, f"{user.username} is now staff.")
        elif action == "remove":
            user.is_staff = False
            user.save()
            messages.info(request, f"{user.username} is no longer staff.")

        return redirect("user-list")