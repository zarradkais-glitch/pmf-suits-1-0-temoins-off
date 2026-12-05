import json, csv, io
from datetime import datetime, timezone
import streamlit as st
from supabase import create_client

st.set_page_config(page_title='PMF SUITS — Witness Portal', page_icon='⚖️', layout='wide')
NAVY, PANEL, GOLD, CREAM, MUTED = '#0B1424', '#172231', '#C6A86A', '#F2F0E9', '#AAB3C0'
st.markdown(f'''<style>
.stApp{{background:linear-gradient(145deg,{NAVY},#080D15);color:{CREAM}}}
.block-container{{max-width:1180px;padding-top:2rem}}
h1,h2,h3,p,label{{color:{CREAM}!important}}
.portal-kicker{{color:{GOLD};letter-spacing:.2em;text-transform:uppercase;font-size:.72rem;font-weight:700}}
.portal-card{{background:{PANEL};border:1px solid #293649;border-radius:14px;padding:1.2rem}}
.small-note{{color:{MUTED};font-size:.82rem}}
.stButton>button,.stDownloadButton>button{{background:{GOLD};color:#101722;border:1px solid {GOLD};font-weight:700;border-radius:8px}}
.stTextInput input,.stTextArea textarea,.stNumberInput input{{background:#0D1622!important;color:{CREAM}!important}}
[data-testid=stMetric]{{background:{PANEL};border:1px solid #293649;padding:1rem;border-radius:12px}}
</style>''', unsafe_allow_html=True)

try:
    URL, ANON, SERVICE = st.secrets['SUPABASE_URL'], st.secrets['SUPABASE_ANON_KEY'], st.secrets['SUPABASE_SERVICE_ROLE_KEY']
    anon = create_client(URL, ANON)
    admin = create_client(URL, SERVICE)
except Exception:
    st.error('Configuration Supabase manquante. Consulte README.md et configure les secrets de l’application.')
    st.stop()

def data(resp): return getattr(resp, 'data', None)
def user_client(): return st.session_state.get('db', anon)
def now(): return datetime.now(timezone.utc).isoformat()
def logout():
    try: user_client().auth.sign_out()
    except Exception: pass
    for k in ('user','db','profile'): st.session_state.pop(k, None)
    st.rerun()
def save(code, payload):
    user_client().table('mission_submissions').upsert({'witness_id':st.session_state.user.id,'mission_code':code,'payload':payload,'updated_at':now()},on_conflict='witness_id,mission_code').execute()
    st.success('Réponses enregistrées. Tu peux reprendre cette mission plus tard.')
    st.rerun()
def get_submission(code):
    r=user_client().table('mission_submissions').select('*').eq('witness_id',st.session_state.user.id).eq('mission_code',code).maybe_single().execute()
    return data(r) or {}
def admin_rows(table): return data(admin.table(table).select('*').execute()) or []
def login():
    st.markdown('<div class="portal-kicker">Le Barreau PMF · PMF Suits 1.0</div>',unsafe_allow_html=True)
    st.title('WITNESS PORTAL')
    st.write('Un espace individuel de préparation, d’observation et d’analyse judiciaire.')
    _,mid,_=st.columns([1,1.2,1])
    with mid:
        st.markdown('<div class="portal-card">',unsafe_allow_html=True)
        st.subheader('Connexion sécurisée')
        with st.form('login'):
            email=st.text_input('Identifiant / adresse de connexion')
            password=st.text_input('Mot de passe',type='password')
            go=st.form_submit_button('Accéder à mon espace',use_container_width=True)
        st.markdown('<p class="small-note">Les comptes sont créés par le Bureau exécutif. Aucune inscription publique.</p></div>',unsafe_allow_html=True)
        if go:
            try:
                res=anon.auth.sign_in_with_password({'email':email.strip(),'password':password})
                db=create_client(URL,ANON); db.auth.set_session(res.session.access_token,res.session.refresh_token)
                p=data(db.table('witness_profiles').select('*').eq('user_id',res.user.id).maybe_single().execute())
                if not p: st.error('Profil non configuré. Contacte le Bureau exécutif.'); return
                st.session_state.user=res.user; st.session_state.db=db; st.session_state.profile=p; st.rerun()
            except Exception: st.error('Identifiant ou mot de passe incorrect, ou compte non configuré.')

def admin_panel():
    st.markdown('<div class="portal-kicker">Bureau exécutif · Administration</div>',unsafe_allow_html=True); st.title('Administration du portail')
    tabs=st.tabs(['Vue d’ensemble','Comptes témoins','Dossiers & horaires','Travaux & évaluations','Distinctions'])
    people=admin_rows('witness_profiles'); works=admin_rows('mission_submissions')
    with tabs[0]:
        a,b,c=st.columns(3); a.metric('Comptes témoins',sum(x['role']=='witness' for x in people)); b.metric('Travaux enregistrés',len(works)); c.metric('Procès représentés',len(set(x.get('court_name') for x in people if x.get('court_name'))))
        rows=[]
        for p in people:
            done={w['mission_code'] for w in works if w['witness_id']==p['user_id']}
            rows.append({'Témoin':p['first_name']+' '+p['last_name'],'Procès':p.get('court_name') or '—','Personnage':p.get('character_name') or '—','Progression':f'{len(done)}/4','Missions enregistrées':', '.join(sorted(done))})
        st.dataframe(rows,use_container_width=True,hide_index=True)
    with tabs[1]:
        st.subheader('Créer un compte témoin')
        with st.form('neww'):
            a,b=st.columns(2); first=a.text_input('Prénom'); last=b.text_input('Nom'); email=a.text_input('Email de connexion'); pwd=b.text_input('Mot de passe initial',type='password'); court=a.text_input('Procès attribué'); character=b.text_input('Personnage'); desc=st.text_area('Fonction / présentation'); time=a.text_input('Horaire du témoignage'); instructions=b.text_area('Instructions personnalisées'); create=st.form_submit_button('Créer le compte')
        if create:
            if not all([first.strip(),last.strip(),email.strip(),pwd,court.strip()]): st.error('Prénom, nom, email, mot de passe et procès obligatoires.')
            elif len(pwd)<8: st.error('Mot de passe : 8 caractères minimum.')
            else:
                try:
                    u=admin.auth.admin.create_user({'email':email.strip(),'password':pwd,'email_confirm':True,'user_metadata':{'first_name':first,'last_name':last}}).user
                    admin.table('witness_profiles').insert({'user_id':u.id,'first_name':first.strip(),'last_name':last.strip(),'email':email.strip(),'role':'witness','court_name':court.strip(),'character_name':character,'role_description':desc,'testimony_time':time,'instructions':instructions}).execute()
                    st.success('Compte créé. Transmets les identifiants individuellement.'); st.rerun()
                except Exception as e: st.error(f'Création impossible : {e}')
        st.divider(); st.subheader('Comptes existants')
        st.dataframe([{'Prénom':p['first_name'],'Nom':p['last_name'],'Email':p['email'],'Procès':p.get('court_name'),'Rôle':p['role']} for p in people],use_container_width=True,hide_index=True)
        opts={f"{p['first_name']} {p['last_name']} · {p['email']}":p for p in people if p['role']=='witness'}
        chosen=st.selectbox('Compte à supprimer',['']+list(opts))
        if chosen and st.button('Supprimer définitivement le compte'):
            try: admin.auth.admin.delete_user(opts[chosen]['user_id']); st.success('Compte supprimé.'); st.rerun()
            except Exception as e: st.error(str(e))
    with tabs[2]:
        opts={f"{p['first_name']} {p['last_name']} · {p.get('court_name','')}":p for p in people if p['role']=='witness'}
        chosen=st.selectbox('Témoin à gérer',['']+list(opts),key='dossier')
        if chosen:
            p=opts[chosen]; old=data(admin.table('witness_dossiers').select('*').eq('witness_id',p['user_id']).maybe_single().execute()) or {}; content=old.get('content') or {}
            with st.form('dossierform'):
                identity=st.text_area('Identité et personnalité',content.get('identity','')); context=st.text_area('Contexte de l’affaire',content.get('context','')); facts=st.text_area('Éléments connus',content.get('known_facts','')); timeline=st.text_area('Chronologie',content.get('timeline','')); disclose=st.text_area('Informations autorisées à révéler',content.get('authorized_disclosure','')); guide=st.text_area('Consignes de témoignage',content.get('testimony_guidance','')); sd=st.form_submit_button('Enregistrer le dossier')
            if sd:
                admin.table('witness_dossiers').upsert({'witness_id':p['user_id'],'content':{'identity':identity,'context':context,'known_facts':facts,'timeline':timeline,'authorized_disclosure':disclose,'testimony_guidance':guide},'updated_at':now()},on_conflict='witness_id').execute(); st.success('Dossier enregistré.'); st.rerun()
            with st.form('profileedit'):
                court=st.text_input('Procès',p.get('court_name') or ''); time=st.text_input('Horaire',p.get('testimony_time') or ''); ins=st.text_area('Instructions personnalisées',p.get('instructions') or ''); sp=st.form_submit_button('Mettre à jour le profil')
            if sp:
                admin.table('witness_profiles').update({'court_name':court,'testimony_time':time,'instructions':ins}).eq('user_id',p['user_id']).execute(); st.success('Profil mis à jour.'); st.rerun()
    with tabs[3]:
        if works:
            names={p['user_id']:p['first_name']+' '+p['last_name'] for p in people}; mapping={f"{names.get(w['witness_id'],'Témoin')} · {w['mission_code']} · {w.get('updated_at','')}":w for w in works}; key=st.selectbox('Travail à consulter',list(mapping)); w=mapping[key]; st.json(w.get('payload',{})); st.download_button('Télécharger ce travail (JSON)',json.dumps({'witness':names.get(w['witness_id']),**w},ensure_ascii=False,indent=2),f"{w['mission_code']}_{w['witness_id'][:8]}.json",'application/json')
            out=io.StringIO(); wr=csv.DictWriter(out,fieldnames=['witness','mission_code','updated_at','payload']); wr.writeheader()
            for w in works: wr.writerow({'witness':names.get(w['witness_id'],''),'mission_code':w['mission_code'],'updated_at':w.get('updated_at',''),'payload':json.dumps(w.get('payload',{}),ensure_ascii=False)})
            st.download_button('Exporter tous les travaux (CSV)',out.getvalue().encode('utf-8-sig'),'witness_submissions.csv','text/csv')
        else: st.info('Aucun travail enregistré.')
    with tabs[4]:
        st.info('Les distinctions sont attribuées manuellement par le Bureau, jamais automatiquement selon les notes.')
        with st.form('awards'):
            x=st.text_input('Best Witness Performance — lauréat'); y=st.text_input('Best Judicial Observer — lauréat'); z=st.text_input('Best Written Report — lauréat'); note=st.text_area('Notes internes'); saveaw=st.form_submit_button('Enregistrer')
        if saveaw:
            admin.table('portal_settings').upsert({'setting_key':'final_awards','setting_value':{'best_witness_performance':x,'best_judicial_observer':y,'best_written_report':z,'internal_notes':note}},on_conflict='setting_key').execute(); st.success('Distinctions enregistrées.')

def witness_panel(p):
    uid=st.session_state.user.id; first=p.get('first_name','Témoin')
    a,b=st.columns([5,1]); a.markdown('<div class="portal-kicker">Le Barreau PMF · Espace témoin</div>',unsafe_allow_html=True); a.title(f'Welcome, {first}.'); a.caption('Votre espace personnel de préparation et d’analyse judiciaire.')
    if b.button('Déconnexion'): logout()
    x,y,z=st.columns(3); x.metric('Procès',p.get('court_name') or 'À confirmer'); y.metric('Personnage',p.get('character_name') or 'À confirmer'); z.metric('Témoignage',p.get('testimony_time') or 'À confirmer')
    st.markdown('<div class="portal-card">',unsafe_allow_html=True); st.subheader('Votre fonction'); st.write(p.get('role_description') or 'Votre fonction sera précisée par le Bureau.')
    if p.get('instructions'): st.markdown('**Instructions personnalisées**'); st.write(p['instructions'])
    st.markdown('</div>',unsafe_allow_html=True)
    d=data(user_client().table('witness_dossiers').select('*').eq('witness_id',uid).maybe_single().execute()) or {}; dossier=d.get('content') or {}
    codes=['mission_02','mission_03','mission_04','mission_05']; saved={c:get_submission(c) for c in codes}; count=sum(bool(saved[c]) for c in codes)
    st.subheader('Mission progress'); st.progress(count/4); st.caption(f'{count} mission(s) sur 4 avec une réponse enregistrée.')
    t1,t2,t3,t4,t5=st.tabs(['01 · Preparation','02 · Observation','03 · Evaluation','04 · Report','05 · Reflection'])
    with t1:
        st.subheader('Witness Preparation'); st.caption('Dossier fourni par le Bureau — lecture seule.')
        if not dossier: st.info('Votre dossier personnel n’a pas encore été déposé.')
        for title,key in [('Identité et personnalité','identity'),('Contexte de l’affaire','context'),('Éléments connus','known_facts'),('Chronologie','timeline'),('Informations autorisées à révéler','authorized_disclosure'),('Consignes relatives au témoignage','testimony_guidance')]:
            with st.expander(title): st.write(dossier.get(key) or 'Aucune information fournie.')
        st.warning('Reste fidèle aux informations de ton dossier. N’invente pas de faits et ne révèle pas d’informations non autorisées.')
    with t2:
        st.subheader('Judicial Observation'); old=saved['mission_02'].get('payload',{})
        with st.form('obs'):
            a=st.text_area('Meilleur argument de la défense',old.get('defense_argument','')); b=st.text_area('Meilleur argument de l’accusation',old.get('prosecution_argument','')); c=st.text_area('Contradiction la plus intéressante',old.get('key_contradiction','')); d=st.text_area('Question la plus pertinente posée par un avocat',old.get('best_question','')); e=st.text_area('Élément qui aurait mérité davantage d’approfondissement',old.get('underexplored_point','')); go=st.form_submit_button('Enregistrer mes observations')
        if go: save('mission_02',{'defense_argument':a,'prosecution_argument':b,'key_contradiction':c,'best_question':d,'underexplored_point':e})
    with t3:
        st.subheader('Performance Evaluation'); st.caption('Évaluation confidentielle, visible uniquement par le Bureau exécutif. Reste impartial et précis.'); old=saved['mission_03'].get('payload',{})
        with st.form('eval'):
            target=st.text_input('Avocat / procureur évalué',old.get('person_evaluated','')); st.markdown('**Note de 1 (à améliorer) à 5 (excellent)**'); clarity=st.slider('Clarté de l’expression',1,5,int(old.get('clarity',3))); argument=st.slider('Qualité de l’argumentation',1,5,int(old.get('argumentation',3))); relevance=st.slider('Pertinence des réponses',1,5,int(old.get('relevance',3))); eloquence=st.slider('Éloquence',1,5,int(old.get('eloquence',3))); conviction=st.slider('Capacité à convaincre',1,5,int(old.get('conviction',3))); comment=st.text_area('Commentaire confidentiel',old.get('comment','')); go=st.form_submit_button('Enregistrer mon évaluation')
        if go: save('mission_03',{'person_evaluated':target,'clarity':clarity,'argumentation':argument,'relevance':relevance,'eloquence':eloquence,'conviction':conviction,'comment':comment})
    with t4:
        st.subheader('The Judicial Report'); old=saved['mission_04'].get('payload',{})
        with st.form('report'):
            title=st.text_input('Titre du rapport',old.get('title','Rapport judiciaire')); a=st.text_area('Résumé des arguments de l’accusation',old.get('prosecution_summary',''),height=110); b=st.text_area('Résumé des arguments de la défense',old.get('defense_summary',''),height=110); c=st.text_area('Principaux éléments examinés',old.get('key_evidence',''),height=110); d=st.text_area('Points forts et faiblesses des deux positions',old.get('strengths_weaknesses',''),height=110); e=st.text_area('Réflexion personnelle sur les débats',old.get('personal_analysis',''),height=110); go=st.form_submit_button('Envoyer / enregistrer mon rapport')
        if go: save('mission_04',{'title':title,'prosecution_summary':a,'defense_summary':b,'key_evidence':c,'strengths_weaknesses':d,'personal_analysis':e})
    with t5:
        st.subheader('Independent Legal Reflection'); st.markdown('**Si vous deviez prendre une décision sur la base des arguments présentés aujourd’hui, quelle serait-elle et pourquoi ?**'); st.caption('Exercice pédagogique uniquement : cette réflexion ne constitue pas le délibéré officiel et ne confère aucun pouvoir de décision judiciaire.'); old=saved['mission_05'].get('payload',{})
        with st.form('reflection'):
            answer=st.text_area('Votre raisonnement',old.get('reflection',''),height=250,placeholder='Exposez votre position, les arguments qui la fondent et les éléments qui ont pesé dans votre analyse…'); go=st.form_submit_button('Enregistrer ma réflexion')
        if go: save('mission_05',{'reflection':answer})
    st.caption('Confidentialité : votre dossier et vos réponses sont personnels. Les évaluations et travaux sont consultables par le Bureau exécutif. Les témoins ne participent jamais au délibéré officiel.')

if 'user' not in st.session_state: login()
else:
    p=st.session_state.get('profile')
    if not p:
        p=data(user_client().table('witness_profiles').select('*').eq('user_id',st.session_state.user.id).maybe_single().execute())
        st.session_state.profile=p
    if not p: st.error('Profil introuvable. Contacte le Bureau exécutif.'); st.button('Déconnexion',on_click=logout)
    elif p.get('role')=='admin':
        a,b=st.columns([5,1]); a.markdown('<div class="portal-kicker">PMF SUITS 1.0</div>',unsafe_allow_html=True)
        if b.button('Déconnexion'): logout()
        admin_panel()
    else: witness_panel(p)
