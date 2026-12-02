from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.contrib.auth.tokens import default_token_generator
from clubs.models import Club, ClubMembership, ClubRole

User = get_user_model()

class ClubTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.staff_user = User.objects.create_user(username='staffuser', password='Password123!', is_staff=True)
        self.normal_user = User.objects.create_user(username='normaluser', password='Password123!')
        self.other_user = User.objects.create_user(username='otheruser', password='Password123!')

    def test_create_club_assigns_president_role(self):
        self.client.login(username='staffuser', password='Password123!')
        response = self.client.post(reverse('create-club'), {
            'name': 'Robotics Club',
            'description': 'A club for robotics lovers.',
        })
        club = Club.objects.get(name='Robotics Club')
        self.assertRedirects(response, reverse('club-detail', kwargs={'club_id': club.id}))

        # Verify creator is confirmed member and has President role
        membership = ClubMembership.objects.get(club=club, user=self.staff_user)
        self.assertTrue(membership.confirmed)
        self.assertEqual(membership.role.role_name, 'President')

    def test_normal_user_cannot_create_club(self):
        self.client.login(username='normaluser', password='Password123!')
        response = self.client.post(reverse('create-club'), {
            'name': 'Hacker Club',
            'description': 'Description',
        })
        self.assertRedirects(response, reverse('club-list'))
        self.assertFalse(Club.objects.filter(name='Hacker Club').exists())

    def test_join_and_approve_membership(self):
        club = Club.objects.create(name='IT Club', description='IT Club desc')
        ClubRole.objects.create(club=club, role_name='President')
        ClubRole.objects.create(club=club, role_name='Member')

        # Normal user requests to join
        self.client.login(username='normaluser', password='Password123!')
        join_resp = self.client.post(reverse('join-club', kwargs={'club_id': club.id}))
        self.assertRedirects(join_resp, reverse('club-detail', kwargs={'club_id': club.id}))

        membership = ClubMembership.objects.get(club=club, user=self.normal_user)
        self.assertFalse(membership.confirmed)

        # Other normal user cannot approve
        self.client.login(username='otheruser', password='Password123!')
        appr_resp = self.client.get(reverse('approve-member', kwargs={'membership_id': membership.id}))
        self.assertRedirects(appr_resp, reverse('club-detail', kwargs={'club_id': club.id}))
        membership.refresh_from_db()
        self.assertFalse(membership.confirmed)

        # Staff can approve
        self.client.login(username='staffuser', password='Password123!')
        appr_resp2 = self.client.get(reverse('approve-member', kwargs={'membership_id': membership.id}))
        self.assertRedirects(appr_resp2, reverse('pending-requests', kwargs={'club_id': club.id}))
        membership.refresh_from_db()
        self.assertTrue(membership.confirmed)

    def test_token_confirm_membership(self):
        club = Club.objects.create(name='Drama Club')
        membership = ClubMembership.objects.create(club=club, user=self.normal_user, confirmed=False)
        token = default_token_generator.make_token(self.normal_user)

        url = reverse('confirm-membership', kwargs={'membership_id': membership.id, 'token': token})
        resp = self.client.get(url)
        self.assertRedirects(resp, reverse('club-detail', kwargs={'club_id': club.id}))
        membership.refresh_from_db()
        self.assertTrue(membership.confirmed)

    def test_delete_club_permission(self):
        club = Club.objects.create(name='Chess Club')
        # Normal user cannot delete
        self.client.login(username='normaluser', password='Password123!')
        del_resp = self.client.post(reverse('delete-club', kwargs={'club_id': club.id}))
        self.assertRedirects(del_resp, reverse('club-detail', kwargs={'club_id': club.id}))
        self.assertTrue(Club.objects.filter(id=club.id).exists())

        # Staff user can delete
        self.client.login(username='staffuser', password='Password123!')
        del_resp2 = self.client.post(reverse('delete-club', kwargs={'club_id': club.id}))
        self.assertRedirects(del_resp2, reverse('club-list'))
        self.assertFalse(Club.objects.filter(id=club.id).exists())


class ClubFormWhiteBoxTests(TestCase):
    """White-box basis path tests for ClubForm.clean_created_at (clubs/forms.py)."""

    def test_clean_created_at_empty_defaults_to_now_path(self):
        from clubs.forms import ClubForm

        form = ClubForm(data={'name': 'AI Club', 'description': 'AI research'})
        self.assertTrue(form.is_valid(), form.errors)
        self.assertIsNotNone(form.cleaned_data['created_at'])

    def test_clean_created_at_provided_value_path(self):
        from clubs.forms import ClubForm

        form = ClubForm(data={
            'name': 'Cyber Club',
            'description': 'Security club',
            'created_at': '2026-01-15',
        })
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['created_at'].strftime('%Y-%m-%d'), '2026-01-15')


class ClubModeratorRBACTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.president = User.objects.create_user(username='pres', password='Password123!')
        self.student = User.objects.create_user(username='stud', password='Password123!')
        self.club = Club.objects.create(name='AI Society', description='AI club')
        self.other_club = Club.objects.create(name='Photo Club', description='Photo club')
        pres_role = ClubRole.objects.create(club=self.club, role_name='President')
        ClubMembership.objects.create(club=self.club, user=self.president, role=pres_role, confirmed=True)

    def test_president_has_moderator_context_only_on_own_club(self):
        self.client.login(username='pres', password='Password123!')
        own_resp = self.client.get(reverse('club-detail', kwargs={'club_id': self.club.id}))
        self.assertEqual(own_resp.status_code, 200)
        self.assertTrue(own_resp.context['is_club_moderator'])
        self.assertContains(own_resp, 'Club Moderator')
        self.assertContains(own_resp, 'Join Requests')

        other_resp = self.client.get(reverse('club-detail', kwargs={'club_id': self.other_club.id}))
        self.assertEqual(other_resp.status_code, 200)
        self.assertFalse(other_resp.context['is_club_moderator'])
        self.assertNotContains(other_resp, 'Join Requests')

    def test_president_can_approve_inline_and_return_to_club_detail(self):
        pending = ClubMembership.objects.create(club=self.club, user=self.student, confirmed=False)
        self.client.login(username='pres', password='Password123!')
        resp = self.client.post(
            reverse('approve-member', kwargs={'membership_id': pending.id}),
            {'next': 'club-detail'},
        )
        self.assertRedirects(resp, reverse('club-detail', kwargs={'club_id': self.club.id}))
        pending.refresh_from_db()
        self.assertTrue(pending.confirmed)
