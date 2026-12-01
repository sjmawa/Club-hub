from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.core import mail
from django.contrib.auth.tokens import default_token_generator
from django.urls import reverse
from users.forms import CustomRegisterForm

User = get_user_model()

class UserAuthTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_signup_creates_inactive_user_and_sends_email(self):
        response = self.client.post(reverse('sign-up'), {
            'username': 'newstudent',
            'first_name': 'New',
            'last_name': 'Student',
            'email': 'newstudent@example.com',
            'contact': '01712345678',
            'password1': 'StrongPass123!',
            'confirm_password': 'StrongPass123!',
        })
        self.assertRedirects(response, reverse('sign-in'))
        
        user = User.objects.get(username='newstudent')
        self.assertFalse(user.is_active)
        self.assertEqual(user.contact, '01712345678')

        # Verify email was sent
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Activate Your Account", mail.outbox[0].subject)
        self.assertIn(str(user.id), mail.outbox[0].body)

        # Verify token activation
        token = default_token_generator.make_token(user)
        activate_url = reverse('activate_user', kwargs={'user_id': user.id, 'token': token})
        act_response = self.client.get(activate_url)
        self.assertRedirects(act_response, reverse('sign-in'))

        user.refresh_from_db()
        self.assertTrue(user.is_active)

    def test_contact_number_normalization(self):
        # Test +880 format
        form = CustomRegisterForm(data={
            'username': 'phoneuser1',
            'email': 'phone1@example.com',
            'contact': '+8801812345678',
            'password1': 'Pass123!456',
            'confirm_password': 'Pass123!456',
        })
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['contact'], '01812345678')

        # Test optional contact
        form_no_contact = CustomRegisterForm(data={
            'username': 'phoneuser2',
            'email': 'phone2@example.com',
            'contact': '',
            'password1': 'Pass123!456',
            'confirm_password': 'Pass123!456',
        })
        self.assertTrue(form_no_contact.is_valid(), form_no_contact.errors)

    def test_password_mismatch(self):
        form = CustomRegisterForm(data={
            'username': 'mismatchuser',
            'email': 'mismatch@example.com',
            'password1': 'Password123!',
            'confirm_password': 'DifferentPass!',
        })
        self.assertFalse(form.is_valid())
        self.assertIn('confirm_password', form.errors)

    def test_signin_and_signout(self):
        user = User.objects.create_user(username='activeuser', password='Password123!', is_active=True)
        login_resp = self.client.post(reverse('sign-in'), {
            'username': 'activeuser',
            'password': 'Password123!'
        })
        self.assertRedirects(login_resp, reverse('home'))

        logout_resp = self.client.get(reverse('sign-out'))
        self.assertRedirects(logout_resp, reverse('home'))


class CustomRegisterFormWhiteBoxTests(TestCase):
    """White-box basis path tests for CustomRegisterForm (users/forms.py)."""

    def _base_data(self, **overrides):
        data = {
            'username': 'wb_user',
            'first_name': 'White',
            'last_name': 'Box',
            'email': 'wb_user@example.com',
            'contact': '01712345678',
            'password1': 'StrongPass123!',
            'confirm_password': 'StrongPass123!',
        }
        data.update(overrides)
        return data

    # --- clean_username() basis paths (CC = 3) ---
    def test_clean_username_path1_new_user(self):
        form = CustomRegisterForm(data=self._base_data(username='fresh_user'))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['username'], 'fresh_user')

    def test_clean_username_path2_inactive_user_deleted(self):
        User.objects.create_user(
            username='inactive_u', email='old@example.com', password='Password123!', is_active=False
        )
        form = CustomRegisterForm(data=self._base_data(username='inactive_u'))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(User.objects.filter(username='inactive_u').count(), 0)

    def test_clean_username_path3_active_user_error(self):
        User.objects.create_user(
            username='active_u', email='active@example.com', password='Password123!', is_active=True
        )
        form = CustomRegisterForm(data=self._base_data(username='active_u'))
        self.assertFalse(form.is_valid())
        self.assertIn('username', form.errors)

    # --- clean_email() basis paths (CC = 3) ---
    def test_clean_email_path1_new_email(self):
        form = CustomRegisterForm(data=self._base_data(email='fresh_email@example.com'))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['email'], 'fresh_email@example.com')

    def test_clean_email_path2_inactive_user_deleted(self):
        User.objects.create_user(
            username='old_u', email='reclaim@example.com', password='Password123!', is_active=False
        )
        form = CustomRegisterForm(data=self._base_data(email='reclaim@example.com'))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(User.objects.filter(email='reclaim@example.com').count(), 0)

    def test_clean_email_path3_active_user_error(self):
        User.objects.create_user(
            username='other_u', email='taken@example.com', password='Password123!', is_active=True
        )
        form = CustomRegisterForm(data=self._base_data(email='taken@example.com'))
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)

    # --- clean_contact() basis paths (CC = 4) ---
    def test_clean_contact_path1_empty(self):
        form = CustomRegisterForm(data=self._base_data(contact=''))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertFalse(form.cleaned_data['contact'])

    def test_clean_contact_path2_plus880_valid(self):
        form = CustomRegisterForm(data=self._base_data(contact='+8801712345678'))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['contact'], '01712345678')

    def test_clean_contact_path3_local_valid(self):
        form = CustomRegisterForm(data=self._base_data(contact='01912345678'))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.cleaned_data['contact'], '01912345678')

    def test_clean_contact_path4_invalid_format(self):
        form = CustomRegisterForm(data=self._base_data(contact='12345'))
        self.assertFalse(form.is_valid())
        self.assertIn('contact', form.errors)

    # --- clean() basis paths (CC = 4, compound condition) ---
    def test_clean_path1_matching_passwords(self):
        form = CustomRegisterForm(data=self._base_data(
            password1='StrongPass123!', confirm_password='StrongPass123!'
        ))
        self.assertTrue(form.is_valid(), form.errors)

    def test_clean_path2_missing_password1(self):
        form = CustomRegisterForm(data=self._base_data(password1='', confirm_password='StrongPass123!'))
        self.assertFalse(form.is_valid())
        self.assertIn('password1', form.errors)
        self.assertNotIn('confirm_password', form.errors)

    def test_clean_path3_missing_confirm_password(self):
        form = CustomRegisterForm(data=self._base_data(password1='StrongPass123!', confirm_password=''))
        self.assertFalse(form.is_valid())
        self.assertIn('confirm_password', form.errors)
        self.assertNotIn('Passwords do not match.', form.errors['confirm_password'])

    def test_clean_path4_mismatched_passwords(self):
        form = CustomRegisterForm(data=self._base_data(
            password1='StrongPass123!', confirm_password='WrongPassword!'
        ))
        self.assertFalse(form.is_valid())
        self.assertIn('confirm_password', form.errors)
        self.assertIn('Passwords do not match.', form.errors['confirm_password'])
