import base64
from odoo.tests.common import TransactionCase, tagged
from ..controllers.student_agent import StudentPortalAgentEngine


@tagged('post_install', '-at_install')
class TestStudentPortalAgent(TransactionCase):

    def setUp(self):
        super().setUp()
        self.dept = self.env['op.department'].create({'name': 'Test GIMA', 'code': 'TGIMA'})
        self.course = self.env['op.course'].create({
            'name': 'Test AI Track',
            'code': 'TAI',
            'department_id': self.dept.id,
        })
        self.batch = self.env['op.batch'].create({
            'name': 'TAI-A',
            'code': 'TAIA',
            'course_id': self.course.id,
            'start_date': '2026-09-01',
            'end_date': '2027-06-30',
        })
        self.student_user = self.env['res.users'].create({
            'name': 'Test Student',
            'login': 'test_ai_student@enpo.dz',
            'password': 'secret',
            'is_student': True,
            'groups_id': [(6, 0, [self.env.ref('base.group_portal').id])],
        })
        self.student = self.env['op.student'].create({
            'first_name': 'Yanis',
            'last_name': 'Kaci',
            'user_id': self.student_user.id,
            'bonus_points': 150,
            'representative_level': 'class',
            'represented_batch_id': self.batch.id,
        })
        self.env['op.student.course'].create({
            'student_id': self.student.id,
            'course_id': self.course.id,
            'batch_id': self.batch.id,
            'roll_number': 'ENPO-T01',
            'state': 'running',
        })
        self.company = self.env['op.partner.company'].create({
            'name': 'Test Tech Co',
            'email': 'hr@testtech.dz',
            'state': 'validated',
        })
        self.job = self.env['op.student.job'].create({
            'name': 'Python Backend Intern',
            'company_id': self.company.id,
            'description': 'Build FastAPI APIs',
            'department_ids': [(6, 0, [self.dept.id])],
            'state': 'approved',
        })
        self.reward_expensive = self.env['op.campus.reward'].create({
            'name': 'Laptop Pro',
            'category': 'equipment',
            'points_cost': 500,
            'stock_qty': 2,
        })
        self.reward_cheap = self.env['op.campus.reward'].create({
            'name': 'ENPO Cap',
            'category': 'merch',
            'points_cost': 100,
            'stock_qty': 5,
        })
        self.session_store = {}
        self.engine = StudentPortalAgentEngine(self.env, self.student, self.session_store)

    def test_scope_blocks_company_and_admin(self):
        res = self.engine.handle_message('Ouvre /campus/company pour publier une offre')
        self.assertIn('strictement limité au profil étudiant', res['reply'])

    def test_bilingual_profile_and_jobs(self):
        r_fr = self.engine.handle_message('Montre mon profil et mes points')
        self.assertIn('Yanis Kaci', r_fr['reply'])
        self.assertIn('150 pts', r_fr['reply'])

        r_en = self.engine.handle_message('Show matching side jobs')
        self.assertIn('Python Backend Intern', r_en['reply'])

    def test_missing_cv_error_recovery_and_apply(self):
        # Applying without CV returns needs_cv and stores pending action
        r1 = self.engine.handle_message('Postule au Python Backend Intern')
        self.assertTrue(r1.get('needs_cv'))
        self.assertIn('aucun CV', r1['reply'])

        # Upload CV and resume automatically
        self.student.write({
            'cv_file': base64.b64encode(b'%PDF-1.4 fake cv'),
            'cv_filename': 'cv.pdf',
        })
        r2 = self.engine.resume_after_cv_upload()
        self.assertTrue(r2.get('mutated'))
        self.assertIn('Candidature envoyée', r2['reply'])
        self.assertEqual(len(self.student.job_application_ids), 1)

    def test_insufficient_points_interactive_recovery(self):
        r1 = self.engine.handle_message('Redeem Laptop Pro')
        self.assertIn('ENPO Cap', r1['reply'])

        r2 = self.engine.handle_message('ENPO Cap')
        self.assertTrue(r2.get('mutated'))
        self.assertEqual(self.student.campus_points, 50)

    def test_missing_problem_details_interactive_completion(self):
        r1 = self.engine.handle_message('Signaler un problème')
        self.assertIn('titre', r1['reply'].lower())

        r2 = self.engine.handle_message('Titre: Climatisation HS - Description: Salle A2 trop chaude')
        self.assertTrue(r2.get('mutated'))
        self.assertEqual(len(self.student.reported_problem_ids), 1)
