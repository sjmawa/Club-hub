from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from datetime import date
from events.models import Event
from clubs.models import Club

User = get_user_model()

class CoreTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.club = Club.objects.create(name='BUBT Cultural Club', description='Cultural activities')
        self.event = Event.objects.create(
            title='Cultural Night',
            description='Celebration of culture',
            date=date.today(),
            club=self.club
        )

    def test_home_page_renders_without_images(self):
        # Event and Club have no images uploaded
        response = self.client.get(reverse('home'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Cultural Night')
        self.assertContains(response, 'BUBT Cultural Club')

    def test_search(self):
        response = self.client.get(reverse('search'), {'q': 'Cultural'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Cultural Night')
        self.assertContains(response, 'BUBT Cultural Club')


class StyledFormMixinWhiteBoxTests(TestCase):
    """White-box basis path & loop tests for StyledFormMixin.apply_styled_widget (core/forms.py)."""

    # --- Basis Path Testing (CC = 10, 1 test per path) ---
    def test_path1_empty_fields_skip_loop(self):
        from django import forms
        from core.forms import StyledFormMixin

        class EmptyForm(StyledFormMixin, forms.Form):
            pass

        form = EmptyForm()
        self.assertEqual(len(form.fields), 0)

    def test_path2_url_input(self):
        from django import forms
        from core.forms import StyledFormMixin

        class UrlForm(StyledFormMixin, forms.Form):
            website = forms.URLField()

        form = UrlForm()
        self.assertEqual(form.fields['website'].widget.attrs['type'], 'url')
        self.assertEqual(form.fields['website'].widget.attrs['pattern'], 'https?://.*')

    def test_path3_email_input(self):
        from django import forms
        from core.forms import StyledFormMixin

        class EmailForm(StyledFormMixin, forms.Form):
            email = forms.EmailField()

        form = EmailForm()
        self.assertEqual(form.fields['email'].widget.attrs['type'], 'email')
        self.assertEqual(form.fields['email'].widget.attrs['placeholder'], 'Enter email')

    def test_path4_text_input(self):
        from django import forms
        from core.forms import StyledFormMixin

        class TextForm(StyledFormMixin, forms.Form):
            name = forms.CharField()

        form = TextForm()
        self.assertEqual(form.fields['name'].widget.attrs['placeholder'], 'Enter name')
        self.assertEqual(form.fields['name'].widget.attrs['class'], StyledFormMixin.default_classes)

    def test_path5_textarea(self):
        from django import forms
        from core.forms import StyledFormMixin

        class TextareaForm(StyledFormMixin, forms.Form):
            bio = forms.CharField(widget=forms.Textarea)

        form = TextareaForm()
        self.assertEqual(form.fields['bio'].widget.attrs['rows'], 5)

    def test_path6_select_date_widget(self):
        from django import forms
        from core.forms import StyledFormMixin

        class DateForm(StyledFormMixin, forms.Form):
            dob = forms.DateField(widget=forms.SelectDateWidget)

        form = DateForm()
        self.assertIn('border-2 border-gray-300', form.fields['dob'].widget.attrs['class'])

    def test_path7_time_input(self):
        from django import forms
        from core.forms import StyledFormMixin

        class TimeForm(StyledFormMixin, forms.Form):
            start_time = forms.TimeField(widget=forms.TimeInput)

        form = TimeForm()
        self.assertEqual(form.fields['start_time'].widget.attrs['class'], StyledFormMixin.default_classes)

    def test_path8_checkbox_select_multiple(self):
        from django import forms
        from core.forms import StyledFormMixin

        class MultiCheckForm(StyledFormMixin, forms.Form):
            tags = forms.MultipleChoiceField(choices=[('a', 'A')], widget=forms.CheckboxSelectMultiple)

        form = MultiCheckForm()
        self.assertEqual(form.fields['tags'].widget.attrs['class'], 'space-y-2')

    def test_path9_checkbox_input(self):
        from django import forms
        from core.forms import StyledFormMixin

        class CheckForm(StyledFormMixin, forms.Form):
            agree = forms.BooleanField(widget=forms.CheckboxInput)

        form = CheckForm()
        self.assertIn('cursor-pointer', form.fields['agree'].widget.attrs['class'])

    def test_path10_default_else_branch(self):
        from django import forms
        from core.forms import StyledFormMixin

        class SelectForm(StyledFormMixin, forms.Form):
            choice = forms.ChoiceField(choices=[('1', 'One')])

        form = SelectForm()
        self.assertEqual(form.fields['choice'].widget.attrs['class'], StyledFormMixin.default_classes)

    # --- Simple Loop Testing (Slide 46: 0, 1, 2, m passes) ---
    def test_loop_zero_passes(self):
        from django import forms
        from core.forms import StyledFormMixin

        class Loop0Form(StyledFormMixin, forms.Form):
            pass

        self.assertEqual(len(Loop0Form().fields), 0)

    def test_loop_one_pass(self):
        from django import forms
        from core.forms import StyledFormMixin

        class Loop1Form(StyledFormMixin, forms.Form):
            f1 = forms.CharField()

        form = Loop1Form()
        self.assertEqual(len(form.fields), 1)
        self.assertEqual(form.fields['f1'].widget.attrs['class'], StyledFormMixin.default_classes)

    def test_loop_two_passes(self):
        from django import forms
        from core.forms import StyledFormMixin

        class Loop2Form(StyledFormMixin, forms.Form):
            f1 = forms.CharField()
            f2 = forms.EmailField()

        form = Loop2Form()
        self.assertEqual(len(form.fields), 2)
        self.assertEqual(form.fields['f1'].widget.attrs['placeholder'], 'Enter f1')
        self.assertEqual(form.fields['f2'].widget.attrs['type'], 'email')

    def test_loop_many_passes(self):
        from django import forms
        from core.forms import StyledFormMixin

        class Loop5Form(StyledFormMixin, forms.Form):
            f1 = forms.CharField()
            f2 = forms.EmailField()
            f3 = forms.URLField()
            f4 = forms.CharField(widget=forms.Textarea)
            f5 = forms.BooleanField(widget=forms.CheckboxInput)

        form = Loop5Form()
        self.assertEqual(len(form.fields), 5)
        for name, field in form.fields.items():
            self.assertIn('class', field.widget.attrs)
