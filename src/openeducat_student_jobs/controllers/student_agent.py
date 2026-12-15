import difflib
import json
import os
import re
from urllib.parse import urlparse


def detect_language(text, default='fr'):
    t = ' %s ' % (text or '').lower()
    fr_markers = (
        ' je ', ' tu ', ' mon ', ' ma ', ' mes ', ' pour ', ' avec ', ' sur ',
        ' le ', ' la ', ' les ', ' des ', ' du ', ' de ', ' un ', ' une ', ' est ', ' dans ',
        ' ne ', ' pas ', ' plus ', ' titre', ' salle', ' amphi',
        ' emploi ', ' emplois ', ' travail', ' postule', ' postuler', ' vote',
        ' voter', ' élection', ' election', ' problème', ' probleme', ' signaler',
        ' boutique', ' récompense', ' recompense', ' points', ' horaire',
        ' emploi du temps', ' notes', ' note', ' examen', ' profil', ' cv ',
        ' oui', ' non', ' montre', ' affiche', ' cherche', ' échange', ' echange',
        ' annule', ' annuler', ' corrige', ' erreur', ' quel', ' quelle', ' quels', ' quelles',
        ' bonjour', ' salut', ' merci', ' aide', ' avantages', ' candidatures', ' explore',
    )
    en_markers = (
        ' i ', ' my ', ' the ', ' is ', ' in ', ' on ', ' to ', ' of ', ' for ', ' with ',
        ' show ', ' list ', ' find ', ' search ', ' apply ', ' title', ' room ',
        ' vote ', ' election', ' problem', ' report ', ' store', ' reward',
        ' redeem', ' points', ' timetable', ' schedule', ' grades', ' marks',
        ' profile', ' resume', ' yes', ' no ', ' cancel', ' fix ', ' error',
        ' hello', ' hi ', ' help', ' what ', ' which ', ' benefits', ' applications', ' crawl',
    )
    fr_score = sum(1 for m in fr_markers if m in t) + sum(1 for c in t if c in 'éèêàçùôîû')
    en_score = sum(1 for m in en_markers if m in t)
    if fr_score > en_score:
        return 'fr'
    if en_score > fr_score:
        return 'en'
    return default


def fuzzy_pick(query, items, key='name'):
    q = (query or '').strip().lower()
    if not q or not items:
        return None, items[:6]

    m_num = re.fullmatch(r'#?(\d+)', q)
    if m_num:
        val = int(m_num.group(1))
        for it in items:
            if it.get('id') == val:
                return it, []
        if 1 <= val <= len(items):
            return items[val - 1], []

    exact = [it for it in items if (it.get(key) or '').strip().lower() == q]
    if len(exact) == 1:
        return exact[0], []

    substr = [it for it in items if q in (it.get(key) or '').lower()]
    if len(substr) == 1:
        return substr[0], []
    if len(substr) > 1:
        return None, substr[:6]

    scored = []
    for it in items:
        ratio = difflib.SequenceMatcher(None, q, (it.get(key) or '').lower()).ratio()
        scored.append((ratio, it))
    scored.sort(key=lambda x: x[0], reverse=True)
    if scored and scored[0][0] >= 0.50:
        if len(scored) > 1 and (scored[0][0] - scored[1][0]) < 0.08:
            return None, [x[1] for x in scored[:3]]
        return scored[0][1], []
    return None, [x[1] for x in scored[:4]]


class StudentPortalAgentEngine:
    """
    100% local, strictly student-scoped AI agent embedded in the Odoo Student Portal.
    Supports French & English, website crawling/discovery, optional local Ollama
    (OLLAMA_URL, zero external APIs), and interactive self-healing error recovery.
    """

    STUDENT_ROUTES = [
        {'path': '/', 'title': 'ENPO Oran Campus Hub Landing', 'actions': ['browse']},
        {'path': '/campus/jobs', 'title': 'Side Jobs Board (Filtered for Student Track)', 'actions': ['search', 'apply']},
        {'path': '/campus/elections', 'title': 'Active Student Elections', 'actions': ['view', 'vote']},
        {'path': '/campus/problems', 'title': 'Representative Problem Reporting', 'actions': ['view', 'report']},
        {'path': '/campus/profile?tab=overview', 'title': 'Student Overview & CV Upload', 'actions': ['view', 'upload_cv']},
        {'path': '/campus/profile?tab=jobs', 'title': 'Recommended Side Jobs & Conflicts', 'actions': ['view', 'apply']},
        {'path': '/campus/profile?tab=store', 'title': 'University Reward Store', 'actions': ['view', 'redeem']},
        {'path': '/campus/profile?tab=benefits', 'title': 'My Redeemed Benefits', 'actions': ['view']},
        {'path': '/campus/profile?tab=timetable', 'title': 'Weekly Timetable Calendar', 'actions': ['view']},
        {'path': '/campus/profile?tab=grades', 'title': 'Exam Grades & Results', 'actions': ['view']},
        {'path': '/campus/profile?tab=applications', 'title': 'My Job Applications', 'actions': ['view']},
        {'path': '/campus/profile?tab=elections', 'title': 'Active Elections (Portal)', 'actions': ['view', 'vote']},
        {'path': '/campus/profile?tab=problems', 'title': 'Problems (Portal)', 'actions': ['view', 'report']},
        {'path': '/campus/profile?tab=agent', 'title': 'Student AI Assistant', 'actions': ['chat']},
        {'path': '/my', 'title': 'Odoo Standard Student Portal', 'actions': ['view']},
    ]

    FORBIDDEN_PREFIXES = ('/campus/company', '/campus/job/post', '/odoo', '/web/database')

    def __init__(self, env, student, session_store):
        self.env = env
        self.student = student
        self.store = session_store  # dict stored in request.session

    def _msg(self, lang, fr, en):
        return fr if lang == 'fr' else en

    def _get_state(self):
        return self.store.setdefault('enpo_ai_state', {
            'lang': 'fr',
            'pending': None,
            'last_error': None,
        })

    def _set_pending(self, pending):
        st = self._get_state()
        st['pending'] = pending
        self.store['enpo_ai_state'] = st

    def _set_error(self, err):
        st = self._get_state()
        st['last_error'] = err
        self.store['enpo_ai_state'] = st

    def _try_local_ollama(self, message, lang):
        """Optional local Ollama (zero cloud APIs). Returns dict tool decision or None."""
        ollama_url = os.environ.get('OLLAMA_URL', '').strip()
        if not ollama_url:
            return None
        try:
            import requests
            model = os.environ.get('OLLAMA_MODEL', 'qwen2.5:3b')
            sys_prompt = (
                'You are a student-only Odoo Campus Assistant. Output ONLY JSON: '
                '{"intent": "<profile|jobs|apply|elections|vote|problems|report|store|redeem|benefits|applications|timetable|grades|crawl|help|forbidden>", '
                '"query": "<target name/id if any>", "motivation": "<if apply>", "title": "<if report>", "description": "<if report>", "category": "<academic|facility|discipline|administrative|other>", "priority": "<0|1|2|3>"}'
            )
            r = requests.post(
                f'{ollama_url.rstrip("/")}/api/chat',
                json={
                    'model': model,
                    'messages': [
                        {'role': 'system', 'content': sys_prompt},
                        {'role': 'user', 'content': message},
                    ],
                    'stream': False,
                    'format': 'json',
                    'options': {'temperature': 0.1},
                },
                timeout=8,
            )
            if r.status_code == 200:
                content = r.json().get('message', {}).get('content', '')
                m = re.search(r'\{.*\}', content, flags=re.S)
                if m:
                    return json.loads(m.group(0))
        except Exception:
            return None
        return None

    # ------------------------------------------------------------------
    # Student-Scoped Data Readers (live from Odoo ORM as student)
    # ------------------------------------------------------------------
    def _matching_jobs(self, q=''):
        jobs = self.env['op.student.job'].sudo().search([('state', '=', 'approved')]).filtered(
            lambda j: j.is_job_matching_student(self.student)
        )
        if q:
            ql = q.lower()
            jobs = jobs.filtered(
                lambda j: ql in (j.name or '').lower()
                or ql in (j.company_id.name or '').lower()
                or ql in (j.description or '').lower()
            )
        applied_ids = set(self.student.job_application_ids.mapped('job_id').ids)
        out = []
        for j in jobs:
            conflicts = j.check_timetable_conflict(self.student)
            out.append({
                'id': j.id,
                'name': j.name,
                'company': j.company_id.name,
                'time_slot': j.time_slot or j.schedule_type,
                'points': j.points_reward,
                'applied': j.id in applied_ids,
                'conflicts': conflicts,
                'record': j,
            })
        return out

    def _active_elections(self):
        elections = self.env['op.student.election'].sudo().search([('state', '=', 'active')]).filtered(
            lambda e: e.is_student_eligible(self.student)
        )
        voted_ids = set(self.env['op.student.election.vote'].sudo().search([
            ('voter_id', '=', self.student.id),
            ('election_id', 'in', elections.ids),
        ]).mapped('election_id').ids)
        out = []
        for e in elections:
            cands = [{
                'id': c.id,
                'name': c.student_id.name,
                'manifesto': c.manifesto or '',
                'record': c,
            } for c in e.candidate_ids]
            out.append({
                'id': e.id,
                'name': e.name,
                'level': dict(e._fields['level'].selection).get(e.level, e.level),
                'already_voted': e.id in voted_ids,
                'candidates': cands,
                'record': e,
            })
        return out

    def _store_items(self):
        rewards = self.env['op.campus.reward'].sudo().search([('active', '=', True)])
        redeemed_ids = set(
            self.student.reward_order_ids.filtered(lambda o: o.state != 'cancelled').mapped('reward_id').ids
        )
        pts = self.student.campus_points
        out = []
        for r in rewards:
            out.append({
                'id': r.id,
                'name': r.name,
                'cost': r.points_cost,
                'stock': r.stock_qty,
                'redeemed': r.id in redeemed_ids,
                'affordable': (pts >= r.points_cost and r.stock_qty > 0 and r.id not in redeemed_ids),
                'record': r,
            })
        return out

    # ------------------------------------------------------------------
    # Student Actions + Self-Healing & Interactive Error Handling
    # ------------------------------------------------------------------
    def _apply_job(self, job_query='', motivation='', confirm_conflict=False, lang='fr'):
        jobs = self._matching_jobs()
        if not jobs:
            return {'reply': self._msg(lang, "Aucun job approuvé ne correspond à votre filière.", "No approved side jobs match your track.")}

        picked, suggestions = fuzzy_pick(job_query, jobs, key='name')
        if not picked:
            self._set_pending({
                'type': 'select_job',
                'motivation': motivation,
                'confirm_conflict': confirm_conflict,
            })
            opts = '\n'.join(
                f"  {i+1}. {j['name']} ({j['company']}, +{j['points']} pts)"
                for i, j in enumerate((suggestions or jobs)[:6])
            )
            return {
                'reply': self._msg(
                    lang,
                    f"Quel job souhaitez-vous viser ? Répondez par le numéro ou le titre :\n{opts}",
                    f"Which job would you like to apply to? Reply with the number or title:\n{opts}",
                ),
            }

        if picked['applied']:
            return {
                'reply': self._msg(
                    lang,
                    f"Vous avez déjà postulé à « {picked['name']} ».",
                    f"You have already applied to '{picked['name']}'.",
                ),
            }

        if not self.student.cv_file:
            self._set_pending({
                'type': 'upload_cv_for_job',
                'job_id': picked['id'],
                'job_name': picked['name'],
                'motivation': motivation,
                'confirm_conflict': confirm_conflict,
            })
            return {
                'needs_cv': True,
                'reply': self._msg(
                    lang,
                    f"Erreur bloquante : aucun CV n'est enregistré sur votre profil, et le CV est obligatoire pour postuler à « {picked['name']} ». Utilisez le bouton « Joindre CV » ci-dessous pour téléverser votre CV et finaliser automatiquement la candidature.",
                    f"Missing CV error: no CV is attached to your profile, and a CV is required to apply to '{picked['name']}'. Use the 'Attach CV' button below to upload your CV and automatically finish your application.",
                ),
            }

        if picked['conflicts'] and not confirm_conflict:
            self._set_pending({
                'type': 'confirm_job_conflict',
                'job_id': picked['id'],
                'job_name': picked['name'],
                'motivation': motivation,
            })
            c_txt = ', '.join(picked['conflicts'])
            return {
                'reply': self._msg(
                    lang,
                    f"Conflit d'emploi du temps détecté pour « {picked['name']} » ({c_txt}). Voulez-vous quand même postuler ? (oui / non)",
                    f"Timetable conflict detected for '{picked['name']}' ({c_txt}). Do you still want to apply? (yes / no)",
                ),
            }

        final_mot = (motivation or '').strip() or self._msg(
            lang,
            'Étudiant motivé et disponible selon mes créneaux libres.',
            'Motivated student available during my free schedule slots.',
        )
        try:
            self.env['op.student.job.application'].sudo().create({
                'job_id': picked['id'],
                'student_id': self.student.id,
                'motivation': final_mot,
            })
            self._set_pending(None)
            self._set_error(None)
            return {
                'mutated': True,
                'reply': self._msg(
                    lang,
                    f"Candidature envoyée pour « {picked['name']} » (CV joint automatiquement).",
                    f"Application submitted for '{picked['name']}' (profile CV attached automatically).",
                ),
            }
        except Exception as exc:
            err = str(exc)
            self._set_error({'action': 'apply', 'error': err})
            return {
                'reply': self._msg(
                    lang,
                    f"Erreur lors de la candidature : {err}. Souhaitez-vous choisir un autre job ?",
                    f"Application error: {err}. Would you like to pick another job?",
                ),
            }

    def _vote_election(self, candidate_query='', election_query='', lang='fr'):
        elections = self._active_elections()
        if not elections:
            return {'reply': self._msg(lang, "Aucune élection active disponible pour votre classe/promo.", "No active elections available for your class/promo.")}

        open_els = [e for e in elections if not e['already_voted']]
        if not open_els:
            return {'reply': self._msg(lang, "Vous avez déjà voté dans toutes les élections actives.", "You have already voted in all active elections.")}

        target = open_els[0]
        if election_query:
            picked_el, _ = fuzzy_pick(election_query, open_els, key='name')
            if picked_el:
                target = picked_el
        elif len(open_els) > 1 and candidate_query:
            for e in open_els:
                c_hit, _ = fuzzy_pick(candidate_query, e['candidates'], key='name')
                if c_hit:
                    target = e
                    break
        elif len(open_els) > 1 and not candidate_query:
            self._set_pending({'type': 'select_election', 'candidate_query': candidate_query})
            opts = '\n'.join(f"  {i+1}. {e['name']} ({e['level']})" for i, e in enumerate(open_els))
            return {
                'reply': self._msg(
                    lang,
                    f"Plusieurs élections sont ouvertes. Laquelle choisissez-vous ?\n{opts}",
                    f"Multiple elections are open. Which one do you choose?\n{opts}",
                ),
            }

        picked_cand, cand_sug = fuzzy_pick(candidate_query, target['candidates'], key='name')
        if not picked_cand:
            self._set_pending({'type': 'select_candidate', 'election_id': target['id'], 'election_name': target['name']})
            opts = '\n'.join(
                f"  {i+1}. {c['name']} — {c['manifesto']}"
                for i, c in enumerate((cand_sug or target['candidates']))
            )
            return {
                'reply': self._msg(
                    lang,
                    f"Choisissez un candidat pour « {target['name']} » :\n{opts}",
                    f"Choose a candidate for '{target['name']}':\n{opts}",
                ),
            }

        try:
            self.env['op.student.election.vote'].sudo().create({
                'election_id': target['id'],
                'voter_id': self.student.id,
                'candidate_id': picked_cand['id'],
            })
            self._set_pending(None)
            self._set_error(None)
            return {
                'mutated': True,
                'reply': self._msg(
                    lang,
                    f"Vote enregistré pour « {picked_cand['name']} » dans « {target['name']} ».",
                    f"Your vote for '{picked_cand['name']}' in '{target['name']}' has been recorded.",
                ),
            }
        except Exception as exc:
            err = str(exc)
            self._set_error({'action': 'vote', 'error': err})
            return {
                'reply': self._msg(lang, f"Erreur lors du vote : {err}", f"Voting error: {err}"),
            }

    def _report_problem(self, title='', category='academic', priority='1', description='', lang='fr'):
        if not self.student.is_representative:
            return {
                'reply': self._msg(
                    lang,
                    "Seuls les représentants étudiants élus (Chef de Classe, Promo ou École) peuvent signaler un problème.",
                    "Only elected student representatives (Class, Promo, or School Head) can submit problem reports.",
                ),
            }
        if not (title or '').strip() or not (description or '').strip():
            self._set_pending({
                'type': 'complete_problem',
                'title': (title or '').strip(),
                'category': category,
                'priority': priority,
                'description': (description or '').strip(),
            })
            return {
                'reply': self._msg(
                    lang,
                    "Il me manque le titre et/ou la description du problème. Écrivez par exemple : « Titre: Projecteur HS - Description: Salle B12 ne s'allume pas ».",
                    "I need the problem title and description. Reply e.g.: 'Title: Broken projector - Description: Room B12 won't turn on'.",
                ),
            }
        valid_cats = {'academic', 'facility', 'discipline', 'administrative', 'other'}
        cat = category if category in valid_cats else 'other'
        prio = str(priority) if str(priority) in {'0', '1', '2', '3'} else '1'
        try:
            prb = self.env['op.student.problem'].sudo().create({
                'name': title.strip(),
                'category': cat,
                'priority': prio,
                'description': description.strip(),
                'reporter_id': self.student.id,
            })
            self._set_pending(None)
            self._set_error(None)
            return {
                'mutated': True,
                'reply': self._msg(
                    lang,
                    f"Problème {prb.reference} « {prb.name} » signalé et routé vers : {prb.visible_to_summary or 'Administration'}.",
                    f"Problem {prb.reference} '{prb.name}' reported and routed to: {prb.visible_to_summary or 'Administrators'}.",
                ),
            }
        except Exception as exc:
            err = str(exc)
            self._set_error({'action': 'report', 'error': err})
            return {'reply': self._msg(lang, f"Erreur lors du signalement : {err}", f"Problem report error: {err}")}

    def _redeem_reward(self, reward_query='', lang='fr'):
        items = self._store_items()
        pts = self.student.campus_points
        if not items:
            return {'reply': self._msg(lang, "La boutique Reward Store est vide.", "The Reward Store is empty.")}

        picked, suggestions = fuzzy_pick(reward_query, items, key='name')
        if not picked:
            self._set_pending({'type': 'select_reward'})
            opts = '\n'.join(
                f"  {i+1}. {r['name']} — {r['cost']} pts (stock: {r['stock']})"
                for i, r in enumerate((suggestions or items)[:6])
            )
            return {
                'reply': self._msg(
                    lang,
                    f"Votre solde est de {pts} pts. Quelle récompense voulez-vous échanger ?\n{opts}",
                    f"Your balance is {pts} pts. Which reward would you like to redeem?\n{opts}",
                ),
            }

        if picked['redeemed']:
            return {
                'reply': self._msg(
                    lang,
                    f"Vous avez déjà échangé « {picked['name']} » (voir onglet My Benefits).",
                    f"You have already redeemed '{picked['name']}' (see My Benefits tab).",
                ),
            }

        affordable = [r for r in items if r['affordable']]
        if picked['stock'] <= 0 or pts < picked['cost']:
            if affordable:
                self._set_pending({'type': 'select_reward'})
                alt_txt = '\n'.join(f"  {i+1}. {r['name']} ({r['cost']} pts)" for i, r in enumerate(affordable[:4]))
                reason_fr = "en rupture de stock" if picked['stock'] <= 0 else f"coûte {picked['cost']} pts mais vous avez {pts} pts"
                reason_en = "out of stock" if picked['stock'] <= 0 else f"costs {picked['cost']} pts but you only have {pts} pts"
                return {
                    'reply': self._msg(
                        lang,
                        f"Impossible : « {picked['name']} » {reason_fr}.\nRécompenses accessibles avec vos {pts} pts :\n{alt_txt}\nRépondez avec votre choix ou « annuler ».",
                        f"Cannot redeem '{picked['name']}': it {reason_en}.\nRewards you can afford with {pts} pts:\n{alt_txt}\nReply with your choice or 'cancel'.",
                    ),
                }
            return {
                'reply': self._msg(
                    lang,
                    f"Impossible d'échanger « {picked['name']} » ({picked['cost']} pts, votre solde : {pts} pts).",
                    f"Cannot redeem '{picked['name']}' ({picked['cost']} pts, your balance: {pts} pts).",
                ),
            }

        try:
            self.env['op.campus.reward.order'].sudo().create({
                'student_id': self.student.id,
                'reward_id': picked['id'],
                'points_spent': picked['cost'],
            })
            self._set_pending(None)
            self._set_error(None)
            return {
                'mutated': True,
                'reply': self._msg(
                    lang,
                    f"Récompense « {picked['name']} » échangée avec succès pour {picked['cost']} pts !",
                    f"Reward '{picked['name']}' redeemed successfully for {picked['cost']} pts!",
                ),
            }
        except Exception as exc:
            err = str(exc)
            self._set_error({'action': 'redeem', 'error': err})
            return {'reply': self._msg(lang, f"Erreur boutique : {err}", f"Store error: {err}")}

    # ------------------------------------------------------------------
    # Interactive Pending Recovery
    # ------------------------------------------------------------------
    def resume_after_cv_upload(self):
        st = self._get_state()
        lang = st.get('lang', 'fr')
        p = st.get('pending')
        if p and p.get('type') == 'upload_cv_for_job':
            return self._apply_job(
                job_query=str(p['job_id']),
                motivation=p.get('motivation', ''),
                confirm_conflict=p.get('confirm_conflict', False),
                lang=lang,
            )
        return {
            'mutated': True,
            'reply': self._msg(lang, "CV téléversé et enregistré sur votre profil.", "CV uploaded and saved to your profile."),
        }

    def _handle_pending(self, text, lang):
        st = self._get_state()
        p = st.get('pending')
        if not p:
            return None
        low = text.strip().lower()
        if low in ('annule', 'annuler', 'cancel', 'stop', 'non', 'no'):
            self._set_pending(None)
            self._set_error(None)
            return {'reply': self._msg(lang, "Action annulée. Que souhaitez-vous faire ?", "Action cancelled. What else can I do?")}

        ptype = p.get('type')
        if ptype == 'confirm_job_conflict':
            if low in ('oui', 'o', 'yes', 'y', 'ok', 'vas-y', 'confirme', 'confirm', 'continue'):
                return self._apply_job(
                    job_query=str(p['job_id']),
                    motivation=p.get('motivation', ''),
                    confirm_conflict=True,
                    lang=lang,
                )
            return {'reply': self._msg(lang, "Répondez « oui » pour confirmer malgré le conflit, ou « annuler ».", "Reply 'yes' to confirm despite the conflict, or 'cancel'.")}

        if ptype == 'select_job':
            return self._apply_job(job_query=text, motivation=p.get('motivation', ''), confirm_conflict=p.get('confirm_conflict', False), lang=lang)

        if ptype == 'select_election':
            return self._vote_election(candidate_query=p.get('candidate_query', ''), election_query=text, lang=lang)

        if ptype == 'select_candidate':
            return self._vote_election(candidate_query=text, election_query=p.get('election_name', ''), lang=lang)

        if ptype == 'select_reward':
            return self._redeem_reward(reward_query=text, lang=lang)

        if ptype == 'upload_cv_for_job':
            if self.student.cv_file:
                return self.resume_after_cv_upload()
            return {
                'needs_cv': True,
                'reply': self._msg(
                    lang,
                    "Aucun CV détecté pour le moment. Utilisez le bouton « Joindre CV » ci-dessous (ou tapez « annuler »).",
                    "No CV uploaded yet. Use the 'Attach CV' button below (or type 'cancel').",
                ),
            }

        if ptype == 'complete_problem':
            title = p.get('title', '')
            desc = p.get('description', '')
            m_t = re.search(r'(?:titre|title)\s*[:=]\s*([^\n-]+)', text, flags=re.I)
            m_d = re.search(r'(?:description|desc)\s*[:=]\s*(.+)', text, flags=re.I | re.S)
            if m_t:
                title = m_t.group(1).strip()
            if m_d:
                desc = m_d.group(1).strip()
            if not m_t and not m_d:
                if not title:
                    title = text[:80].strip()
                if not desc:
                    desc = text.strip()
            return self._report_problem(title=title, category=p.get('category', 'academic'), priority=p.get('priority', '1'), description=desc, lang=lang)

        return None

    # ------------------------------------------------------------------
    # Main Bilingual Router
    # ------------------------------------------------------------------
    def handle_message(self, user_message):
        st = self._get_state()
        lang = detect_language(user_message, default=st.get('lang', 'fr'))
        st['lang'] = lang
        self.store['enpo_ai_state'] = st

        pending_res = self._handle_pending(user_message, lang)
        if pending_res is not None:
            return pending_res

        t = (user_message or '').strip()
        tl = t.lower()

        # Scope enforcement: strictly student profile only
        if any(bad in tl for bad in self.FORBIDDEN_PREFIXES) or any(
            k in tl for k in ('validate company', 'valider entreprise', 'post a job as company', 'publier offre entreprise', 'admin backend', 'backoffice')
        ):
            return {
                'reply': self._msg(
                    lang,
                    "Accès refusé : cet assistant est strictement limité au profil étudiant (/campus/* et /my). Les actions entreprise ou administrateur sont bloquées.",
                    "Access denied: this assistant is strictly scoped to the student profile (/campus/* and /my). Company and administrator actions are blocked.",
                ),
            }

        # Optional local Ollama classification
        llm_dec = self._try_local_ollama(t, lang)
        if llm_dec and llm_dec.get('intent'):
            intent = llm_dec['intent']
            if intent == 'forbidden':
                return {'reply': self._msg(lang, "Action hors périmètre étudiant.", "Action outside student scope.")}
            if intent == 'apply':
                return self._apply_job(job_query=llm_dec.get('query', ''), motivation=llm_dec.get('motivation', ''), lang=lang)
            if intent == 'vote':
                return self._vote_election(candidate_query=llm_dec.get('query', ''), lang=lang)
            if intent == 'report':
                return self._report_problem(
                    title=llm_dec.get('title', ''),
                    category=llm_dec.get('category', 'academic'),
                    priority=llm_dec.get('priority', '1'),
                    description=llm_dec.get('description', ''),
                    lang=lang,
                )
            if intent == 'redeem':
                return self._redeem_reward(reward_query=llm_dec.get('query', ''), lang=lang)

        if tl in ('aide', 'help', '?', '/help'):
            return {
                'reply': self._msg(
                    lang,
                    "Assistant Étudiant Local (FR/EN) — Exemples :\n"
                    "• « Montre mon profil et mes points »\n"
                    "• « Montre les jobs » / « Postule au job 1 »\n"
                    "• « Montre les élections » / « Vote pour Alex »\n"
                    "• « Signale un problème : ... »\n"
                    "• « Montre la boutique » / « Échange mes points contre Hoodie »\n"
                    "• « Montre mes avantages / candidatures / emploi du temps / notes »\n"
                    "• « Explore le site »",
                    "Local Student Assistant (EN/FR) — Examples:\n"
                    "• 'Show my profile and points'\n"
                    "• 'Show matching jobs' / 'Apply to job 1'\n"
                    "• 'Show active elections' / 'Vote for Alex'\n"
                    "• 'Report a problem: ...'\n"
                    "• 'Show reward store' / 'Redeem Hoodie'\n"
                    "• 'Show my benefits / applications / timetable / exam grades'\n"
                    "• 'Crawl the website'",
                ),
            }

        if any(k in tl for k in ('crawl', 'explore', 'sitemap', 'cartographie', 'pages disponibles')):
            lines = [self._msg(lang, f"Pages étudiantes accessibles ({len(self.STUDENT_ROUTES)}) :", f"Accessible student pages ({len(self.STUDENT_ROUTES)}):")]
            for r in self.STUDENT_ROUTES:
                lines.append(f"  • {r['path']} — {r['title']} [{', '.join(r['actions'])}]")
            return {'reply': '\n'.join(lines)}

        if any(k in tl for k in ('postule', 'postuler', 'candidater', 'apply')):
            q = re.sub(r'.*?\b(postuler?|candidater|apply)\b(?:\s+(?:à|a|au|aux|to|for|pour))?\s*', '', t, flags=re.I).strip()
            mot = ''
            m_mot = re.search(r'(?:motivation|note)\s*[:=]\s*(.+)$', t, flags=re.I)
            if m_mot:
                mot = m_mot.group(1).strip()
                q = q[: q.lower().find(m_mot.group(0).lower())].strip()
            return self._apply_job(job_query=q, motivation=mot, lang=lang)

        if any(k in tl for k in ('vote', 'voter')):
            q = re.sub(r'.*?\b(voter?|vote)\b(?:\s+(?:for|pour))?\s*', '', t, flags=re.I).strip()
            return self._vote_election(candidate_query=q, lang=lang)

        if any(k in tl for k in ('signale', 'signaler', 'report problem', 'report a problem', 'nouveau problème', 'new problem')):
            cat = 'academic'
            if any(k in tl for k in ('salle', 'projecteur', 'clim', 'facility', 'classroom', 'room', 'lab')):
                cat = 'facility'
            elif any(k in tl for k in ('discipline', 'conduct')):
                cat = 'discipline'
            elif any(k in tl for k in ('admin', 'administratif', 'administrative')):
                cat = 'administrative'
            prio = '3' if any(k in tl for k in ('urgent', 'urgente')) else ('2' if any(k in tl for k in ('high', 'haute', 'élevée')) else '1')
            body = re.sub(r'.*?(?:probl[èe]me|problem)\b[^:]*[:\-]?\s*', '', t, flags=re.I).strip()
            title = body[:70] if body else ''
            return self._report_problem(title=title, category=cat, priority=prio, description=body, lang=lang)

        if any(k in tl for k in ('redeem', 'échange', 'echange', 'acheter', 'buy ', 'réclame', 'reclame', 'claim ')):
            q = re.sub(r'.*?\b(redeem|échange[rz]?|echange[rz]?|acheter|buy|réclame[rz]?|reclame[rz]?|claim)\b(?:\s+(?:mes points contre|for|pour))?\s*', '', t, flags=re.I).strip()
            return self._redeem_reward(reward_query=q, lang=lang)

        if any(k in tl for k in ('store', 'boutique', 'récompense', 'recompense', 'reward')):
            items = self._store_items()
            pts = self.student.campus_points
            lines = [self._msg(lang, f"Boutique Reward Store (Solde : {pts} pts) :", f"University Reward Store (Balance: {pts} pts):")]
            for i, r in enumerate(items, 1):
                st_txt = (
                    self._msg(lang, 'Déjà échangé', 'Redeemed') if r['redeemed']
                    else (self._msg(lang, 'Accessible', 'Affordable') if r['affordable'] else self._msg(lang, 'Indisponible / Solde insuffisant', 'Out of stock / Insufficient pts'))
                )
                lines.append(f"  {i}. {r['name']} — {r['cost']} pts (stock: {r['stock']}) [{st_txt}]")
            return {'reply': '\n'.join(lines)}

        if any(k in tl for k in ('benefit', 'avantage', 'mes commandes', 'my orders')):
            orders = self.student.reward_order_ids
            if not orders:
                return {'reply': self._msg(lang, "Vous n'avez encore échangé aucun avantage.", "You haven't redeemed any benefits yet.")}
            return {'reply': '\n'.join(f"  • [{o.reference}] {o.reward_id.name} ({o.points_spent} pts, {o.state})" for o in orders)}

        if any(k in tl for k in ('application', 'candidature', 'mes demandes')):
            apps = self.student.job_application_ids
            if not apps:
                return {'reply': self._msg(lang, "Aucune candidature envoyée pour le moment.", "No job applications submitted yet.")}
            return {'reply': '\n'.join(f"  • {a.job_id.name} @ {a.company_id.name} (+{a.job_id.points_reward} pts) [{a.state}]" for a in apps)}

        if any(k in tl for k in ('job', 'jobs', 'emploi', 'travail', 'stage', 'offre')):
            q = ''
            m_q = re.search(r'(?:cherche|trouve|find|search|for|pour)\s+(.+)$', t, flags=re.I)
            if m_q and not any(w in m_q.group(1).lower() for w in ('les jobs', 'jobs', 'all')):
                q = m_q.group(1).strip()
            jobs = self._matching_jobs(q=q)
            if not jobs:
                return {'reply': self._msg(lang, "Aucun job ne correspond à vos critères.", "No matching side jobs found.")}
            lines = [self._msg(lang, f"{len(jobs)} job(s) compatible(s) :", f"{len(jobs)} matching side job(s):")]
            for i, j in enumerate(jobs, 1):
                flags = []
                if j['applied']:
                    flags.append(self._msg(lang, 'Déjà postulé', 'Applied'))
                if j['conflicts']:
                    flags.append(self._msg(lang, 'Conflit horaire', 'Timetable Conflict'))
                extra = f" [{' | '.join(flags)}]" if flags else ''
                lines.append(f"  {i}. {j['name']} — {j['company']} ({j['time_slot']}, +{j['points']} pts){extra}")
            return {'reply': '\n'.join(lines)}

        if any(k in tl for k in ('élection', 'election', 'candidat')):
            els = self._active_elections()
            if not els:
                return {'reply': self._msg(lang, "Aucune élection active pour votre filière/classe.", "No active elections for your class/promo.")}
            lines = []
            for e in els:
                v_txt = self._msg(lang, 'Déjà voté', 'Already voted') if e['already_voted'] else self._msg(lang, 'Ouverte', 'Open')
                lines.append(f"• {e['name']} ({e['level']}) [{v_txt}]")
                for i, c in enumerate(e['candidates'], 1):
                    lines.append(f"    {i}. {c['name']} — {c['manifesto']}")
            return {'reply': '\n'.join(lines)}

        if any(k in tl for k in ('problème', 'probleme', 'problem', 'incident')):
            prbs = self.env['op.student.problem'].sudo().search([
                '|', '|',
                ('reporter_id', '=', self.student.id),
                ('promo_head_ids', 'in', [self.student.id]),
                ('school_head_ids', 'in', [self.student.id]),
            ])
            if not prbs:
                return {'reply': self._msg(lang, "Aucun problème signalé trouvé.", "No problem reports found.")}
            return {'reply': '\n'.join(f"  • [{p.reference}] {p.name} -> {p.visible_to_summary or '-'} ({p.state})" for p in prbs)}

        if any(k in tl for k in ('emploi du temps', 'timetable', 'horaire', 'planning', 'schedule')):
            batches = self.student.course_detail_ids.filtered(lambda c: c.state == 'running' and c.batch_id).mapped('batch_id')
            sessions = self.env['op.session'].sudo().search([
                ('batch_id', 'in', batches.ids),
                ('state', '!=', 'cancel'),
            ], order='start_datetime asc') if batches else []
            if not sessions:
                return {'reply': self._msg(lang, "Aucune séance trouvée dans votre emploi du temps.", "No classes found in your timetable.")}
            lines = [self._msg(lang, "Votre emploi du temps :", "Your weekly timetable:")]
            for s in sessions:
                lines.append(f"  • {s.type} {s.start_datetime.strftime('%H:%M')}-{s.end_datetime.strftime('%H:%M')} | {s.subject_id.name} ({s.faculty_id.name})")
            return {'reply': '\n'.join(lines)}

        if any(k in tl for k in ('note', 'notes', 'examen', 'grade', 'grades', 'résultat', 'result')):
            results = self.env['op.result.line'].sudo().search([('student_id', '=', self.student.id)])
            if not results:
                return {'reply': self._msg(lang, "Aucune note d'examen publiée pour le moment.", "No exam grades published yet.")}
            return {'reply': '\n'.join(f"  • {r.exam_id.name} ({r.exam_id.subject_id.name}): {r.marks}/{r.exam_id.total_marks} [{r.status}]" for r in results)}

        if any(k in tl for k in ('profil', 'profile', 'point', 'points', 'solde', 'balance', 'overview', 'cv')):
            enr = ', '.join(
                f"{sc.course_id.name} ({sc.course_id.department_id.code or '-'})"
                for sc in self.student.course_detail_ids.filtered(lambda c: c.state == 'running')
            ) or '-'
            return {
                'reply': self._msg(
                    lang,
                    f"Profil : {self.student.name} (ID: {self.student.student_numeric_id or '-'})\n"
                    f"Campus Points : {self.student.campus_points} pts\n"
                    f"CV : {self.student.cv_filename or 'Non téléversé'}\n"
                    f"Filière : {enr}",
                    f"Profile: {self.student.name} (ID: {self.student.student_numeric_id or '-'})\n"
                    f"Campus Points: {self.student.campus_points} pts\n"
                    f"CV: {self.student.cv_filename or 'Not uploaded'}\n"
                    f"Enrollment: {enr}",
                ),
            }

        return {
            'reply': self._msg(
                lang,
                "Demande non reconnue. Tapez « aide » pour voir tout ce que je peux faire sur votre portail étudiant (jobs, votes, boutique, notes, emploi du temps, problèmes, CV).",
                "I didn't recognize that request. Type 'help' to see everything I can do on your student portal (jobs, votes, store, grades, timetable, problems, CV).",
            ),
        }
