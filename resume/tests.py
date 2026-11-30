from portfolio.testing import login_to_admin
from django.test import TestCase
from resume.models import Resume, Skill, WorkExperience

# Create your tests here.


class AdminPagesTests(TestCase):
    """Every admin page renders, and resume entries attach to the one Resume."""

    def setUp(self):
        from django.contrib.auth import get_user_model
        self.user = get_user_model().objects.create_superuser('boss', 'b@example.com', 'pw')
        login_to_admin(self.client, self.user)
        self.resume = Resume.objects.create(name='Jane', headline='Dev', location='Here', about_text='Hi')

    def test_dashboard_and_every_list_and_add_page(self):
        from django.contrib import admin
        response = self.client.get('/admin/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Write a post')
        request = self.client.get('/admin/').wsgi_request
        for model, model_admin in admin.site._registry.items():
            opts = model._meta
            views = ['changelist']
            if model_admin.has_add_permission(request):
                views.append('add')
            for view in views:
                url = f'/admin/{opts.app_label}/{opts.model_name}/' + ('add/' if view == 'add' else '')
                response = self.client.get(url, follow=True)
                self.assertEqual(response.status_code, 200, url)

    def test_singletons_open_their_form(self):
        response = self.client.get('/admin/resume/resume/')
        self.assertRedirects(response, f'/admin/resume/resume/{self.resume.pk}/change/')

    def test_new_section_entry_attaches_to_resume(self):
        response = self.client.post('/admin/resume/workexperience/add/', {
            'title_en': 'Engineer', 'company_en': 'Acme', 'location_en': 'Remote',
            'start_date_en': '2020', 'end_date_en': 'Now', 'title_hr': 'Inženjer',
            'pub_date_0': '2026-01-01', 'pub_date_1': '00:00:00',
            'workexperienceitem_set-TOTAL_FORMS': '1', 'workexperienceitem_set-INITIAL_FORMS': '0',
            'workexperienceitem_set-0-text_en': 'Built things.',
            'workexperienceitem_set-0-text_hr': 'Gradio sam stvari.',
        })
        self.assertEqual(response.status_code, 302)
        work = WorkExperience.objects.get(company_en='Acme')
        self.assertEqual(work.title_hr, 'Inženjer')
        self.assertEqual(work.resume, self.resume)
        self.assertEqual([i.text for i in work.workexperienceitem_set.all()], ['Built things.'])
        self.assertEqual(str(work), 'Engineer, Acme')

    def test_new_skill_attaches_to_resume(self):
        response = self.client.post('/admin/resume/skillgroup/add/', {
            'skill_group_en': 'Languages', 'skill_group_hr': 'Jezici',
            'skill_set-TOTAL_FORMS': '2', 'skill_set-INITIAL_FORMS': '0',
            'skill_set-0-skill_en': 'Python', 'skill_set-1-skill_en': '',
        })
        self.assertEqual(response.status_code, 302)
        self.assertEqual([(s.skill, s.resume) for s in Skill.objects.all()], [('Python', self.resume)])
