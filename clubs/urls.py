from django.urls import path
from clubs.views import (
    ClubListView, ClubDetailView, DeleteClubView, MemberListView, AssignRoleView,
    CreateClubView, JoinClubView, AddRoleView, CancelRequestView, UpdateClubView,
    PendingRequestsView, ApproveMemberView, RejectMemberView, ConfirmMembershipView,
)

urlpatterns = [
    path('', ClubListView.as_view(), name='club-list'),
    path('<int:club_id>/', ClubDetailView.as_view(), name='club-detail'),
    path('create/', CreateClubView.as_view(), name='create-club'),
    path('<int:club_id>/update/', UpdateClubView.as_view(), name='update-club'),
    path('<int:club_id>/delete/', DeleteClubView.as_view(), name='delete-club'),
    path('membership/confirm/<int:membership_id>/<str:token>/', ConfirmMembershipView.as_view(), name='confirm-membership'),
    path('<int:club_id>/add-role/', AddRoleView.as_view(), name='add-role'),
    path('<int:club_id>/join/', JoinClubView.as_view(), name='join-club'),
    path('<int:club_id>/members/', MemberListView.as_view(), name='club-members'),
    path('<int:club_id>/pending/', PendingRequestsView.as_view(), name='pending-requests'),
    path('approve/<int:membership_id>/', ApproveMemberView.as_view(), name='approve-member'),
    path('reject/<int:membership_id>/', RejectMemberView.as_view(), name='reject-member'),
    path('membership/<int:membership_id>/cancel/', CancelRequestView.as_view(), name='cancel-request'),
    path('<int:club_id>/assign-role/', AssignRoleView.as_view(), name='assign-role'),
]
