from django.shortcuts import render, get_object_or_404, redirect
from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.contrib.auth.tokens import default_token_generator
from django.views import View
from django.views.generic import ListView, DetailView
from clubs.models import Club, ClubRole, ClubMembership
from events.models import Event
from clubs.forms import ClubForm, ClubRoleForm


def is_club_admin(user, club):
    if not user.is_authenticated:
        return False
    if user.is_superuser or user.is_staff:
        return True
    return club.memberships.filter(user=user, role__role_name="President", confirmed=True).exists()


class ClubAdminRequiredMixin(LoginRequiredMixin):
    """Ensure the user is authenticated and an admin of the target club."""

    login_url = 'sign-in'
    unauthorized_message = "You are not authorized to perform this action."

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        self.club = get_object_or_404(Club, id=kwargs['club_id'])
        if not is_club_admin(request.user, self.club):
            messages.error(request, self.unauthorized_message)
            return redirect('club-detail', club_id=self.club.id)
        return super().dispatch(request, *args, **kwargs)


class ClubListView(ListView):
    model = Club
    template_name = 'club_list.html'
    context_object_name = 'clubs'


class ClubDetailView(DetailView):
    model = Club
    pk_url_kwarg = 'club_id'
    template_name = 'club_detail.html'
    context_object_name = 'club'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        club = self.object
        is_member = False
        is_pending = False
        membership_id = None

        if self.request.user.is_authenticated:
            membership = ClubMembership.objects.filter(user=self.request.user, club=club).first()
            if membership:
                membership_id = membership.id
                if membership.confirmed:
                    is_member = True
                else:
                    is_pending = True

        members = ClubMembership.objects.filter(club=club, confirmed=True).select_related('user', 'role')
        is_club_moderator = is_club_admin(self.request.user, club)
        pending_requests = (
            ClubMembership.objects.filter(club=club, confirmed=False).select_related('user')
            if is_club_moderator
            else ClubMembership.objects.none()
        )
        context.update({
            'members': members,
            'roles': ClubRole.objects.filter(club=club),
            'is_member': is_member,
            'is_pending': is_pending,
            'is_club_moderator': is_club_moderator,
            'pending_requests': pending_requests,
            'events': Event.objects.filter(club=club).order_by('-date'),
            'committee': members.filter(role__isnull=False),
            'membership_id': membership_id,
        })
        return context


class CreateClubView(LoginRequiredMixin, View):
    login_url = 'sign-in'
    template_name = 'create_club.html'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if not request.user.is_staff and not request.user.is_superuser:
            messages.error(request, "Only staff members can create a club.")
            return redirect('club-list')
        return super().dispatch(request, *args, **kwargs)

    def get(self, request):
        return render(request, self.template_name, {'club_form': ClubForm()})

    def post(self, request):
        club_form = ClubForm(request.POST, request.FILES)
        if club_form.is_valid():
            club = club_form.save()
            president_role, _ = ClubRole.objects.get_or_create(club=club, role_name="President")
            ClubRole.objects.get_or_create(club=club, role_name="Member")
            ClubMembership.objects.create(
                user=request.user, club=club, role=president_role, confirmed=True
            )
            messages.success(request, 'Club created successfully!')
            return redirect('club-detail', club_id=club.id)
        return render(request, self.template_name, {'club_form': club_form})


class JoinClubView(LoginRequiredMixin, View):
    login_url = 'sign-in'

    def _join(self, request, club_id):
        club = get_object_or_404(Club, id=club_id)
        membership, created = ClubMembership.objects.get_or_create(
            user=request.user,
            club=club,
            defaults={'confirmed': False},
        )

        if not created:
            if membership.confirmed:
                messages.info(request, "You are already a confirmed member of this club.")
            else:
                messages.info(request, "You already requested to join. Awaiting approval.")
            return redirect('club-detail', club_id=club.id)

        messages.success(request, "Your request to join the club has been submitted.")
        return redirect('club-detail', club_id=club.id)

    def get(self, request, club_id):
        return self._join(request, club_id)

    def post(self, request, club_id):
        return self._join(request, club_id)


class ConfirmMembershipView(View):
    def get(self, request, membership_id, token):
        membership = get_object_or_404(ClubMembership, id=membership_id)
        if default_token_generator.check_token(membership.user, token):
            membership.confirmed = True
            membership.save()
            messages.success(request, f"Your membership for {membership.club.name} has been confirmed!")
        else:
            messages.error(request, "Confirmation link is invalid or has expired.")
        return redirect('club-detail', club_id=membership.club.id)


class PendingRequestsView(ClubAdminRequiredMixin, View):
    unauthorized_message = "You are not authorized to view pending requests."
    template_name = 'pending_request.html'

    def get(self, request, club_id):
        pending = ClubMembership.objects.filter(club=self.club, confirmed=False)
        return render(request, self.template_name, {'club': self.club, 'pending': pending})


class ApproveMemberView(LoginRequiredMixin, View):
    login_url = 'sign-in'

    def _approve(self, request, membership_id):
        membership = get_object_or_404(ClubMembership, id=membership_id)
        club = membership.club
        if not is_club_admin(request.user, club):
            messages.error(request, "You are not authorized to approve members.")
            return redirect('club-detail', club_id=club.id)

        membership.confirmed = True
        membership.save()
        messages.success(request, f"{membership.user.username} has been approved!")
        if request.POST.get('next') == 'club-detail':
            return redirect('club-detail', club_id=club.id)
        return redirect('pending-requests', club_id=club.id)

    def get(self, request, membership_id):
        return self._approve(request, membership_id)

    def post(self, request, membership_id):
        return self._approve(request, membership_id)


class RejectMemberView(LoginRequiredMixin, View):
    login_url = 'sign-in'

    def _reject(self, request, membership_id):
        membership = get_object_or_404(ClubMembership, id=membership_id)
        club = membership.club
        if not is_club_admin(request.user, club):
            messages.error(request, "You are not authorized to reject members.")
            return redirect('club-detail', club_id=club.id)

        membership.delete()
        messages.warning(request, "Membership request rejected.")
        if request.POST.get('next') == 'club-detail':
            return redirect('club-detail', club_id=club.id)
        return redirect('pending-requests', club_id=club.id)

    def get(self, request, membership_id):
        return self._reject(request, membership_id)

    def post(self, request, membership_id):
        return self._reject(request, membership_id)


class CancelRequestView(LoginRequiredMixin, View):
    login_url = 'sign-in'

    def _cancel(self, request, membership_id):
        membership = get_object_or_404(ClubMembership, id=membership_id)
        if request.user != membership.user:
            messages.error(request, "You are not authorized to cancel this request.")
            return redirect('club-detail', club_id=membership.club.id)

        club_id = membership.club.id
        membership.delete()
        messages.success(request, "Your join request has been canceled.")
        return redirect('club-detail', club_id=club_id)

    def get(self, request, membership_id):
        return self._cancel(request, membership_id)

    def post(self, request, membership_id):
        return self._cancel(request, membership_id)


class UpdateClubView(ClubAdminRequiredMixin, View):
    unauthorized_message = "You are not authorized to update this club."
    template_name = 'update_club.html'

    def get(self, request, club_id):
        form = ClubForm(instance=self.club)
        return render(request, self.template_name, {'club_form': form, 'club': self.club})

    def post(self, request, club_id):
        form = ClubForm(request.POST, request.FILES, instance=self.club)
        if form.is_valid():
            form.save()
            messages.success(request, f"{self.club.name} updated successfully!")
            return redirect('club-detail', club_id=self.club.id)
        return render(request, self.template_name, {'club_form': form, 'club': self.club})


class DeleteClubView(LoginRequiredMixin, View):
    login_url = 'sign-in'
    template_name = 'delete_club_confirm.html'

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        self.club = get_object_or_404(Club, id=kwargs['club_id'])
        if not request.user.is_superuser and not request.user.is_staff:
            messages.error(request, "You do not have permission to delete this club.")
            return redirect('club-detail', club_id=self.club.id)
        return super().dispatch(request, *args, **kwargs)

    def get(self, request, club_id):
        return render(request, self.template_name, {'club': self.club})

    def post(self, request, club_id):
        self.club.delete()
        messages.success(request, "Club deleted successfully!")
        return redirect('club-list')


class AssignRoleView(ClubAdminRequiredMixin, View):
    unauthorized_message = "You are not authorized to assign roles."
    template_name = 'assign_role.html'

    def get(self, request, club_id):
        members = ClubMembership.objects.filter(club=self.club, confirmed=True)
        roles = ClubRole.objects.filter(club=self.club)
        return render(request, self.template_name, {
            'club': self.club,
            'members': members,
            'roles': roles,
        })

    def post(self, request, club_id):
        member_id = request.POST.get('member')
        role_id = request.POST.get('role')

        member = get_object_or_404(ClubMembership, id=member_id, club=self.club)
        role = get_object_or_404(ClubRole, id=role_id, club=self.club)

        member.role = role
        member.save()
        messages.success(request, f"{member.user.username} has been assigned as {role.role_name}.")
        return redirect('club-detail', club_id=self.club.id)


class AddRoleView(ClubAdminRequiredMixin, View):
    unauthorized_message = "You are not authorized to add roles."
    template_name = 'add_role.html'

    def get(self, request, club_id):
        return render(request, self.template_name, {'form': ClubRoleForm(), 'club': self.club})

    def post(self, request, club_id):
        form = ClubRoleForm(request.POST)
        if form.is_valid():
            role = form.save(commit=False)
            role.club = self.club
            role.save()
            messages.success(request, f"Role '{role.role_name}' added successfully!")
            return redirect('assign-role', club_id=self.club.id)
        return render(request, self.template_name, {'form': form, 'club': self.club})


class MemberListView(LoginRequiredMixin, ListView):
    login_url = 'sign-in'
    template_name = 'member_list.html'
    context_object_name = 'members'

    def get_queryset(self):
        self.club = get_object_or_404(Club, id=self.kwargs['club_id'])
        return ClubMembership.objects.filter(club=self.club, confirmed=True)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['club'] = self.club
        return context

