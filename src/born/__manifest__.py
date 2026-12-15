{
    'name': 'Department Born (Kiosk & Portal)',
    'version': '18.0.1.0.0',
    'category': 'Education',
    'summary': 'Department Born interface with specialized Kanban views, routes, schedules, and side-project voting',
    'description': """
        Provides a dedicated Born (kiosk/board) web interface and specialized Kanban views
        for each department in OpenEduCat:
        - Individual route per department (/born/<department_id>)
        - Department overview, specialties (courses), subjects, and teachers
        - Timetable/scheduler per specialty
        - Side-project showcase, selection, and voting
    """,
    'author': 'University Management System',
    'license': 'LGPL-3',
    'depends': [
        'openeducat_core',
        'openeducat_timetable',
        'openeducat_student_jobs',
        'openeducat_student_election',
        'website',
        'mail',
    ],
    'data': [
        'security/ir.model.access.csv',
        'data/enpo_departments.xml',
        'views/born_department_views.xml',
        'views/born_project_views.xml',
        'views/born_templates.xml',
    ],
    'installable': True,
    'application': True,
}
