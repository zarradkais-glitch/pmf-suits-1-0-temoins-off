# PMF SUITS — WITNESS PORTAL

Application privée pour les témoins de PMF SUITS 1.0. Interface Streamlit, authentification et base de données Supabase.

## Fonctionnalités
- Connexion individuelle sans inscription publique.
- Profils témoins : procès, personnage, fonction, horaire et instructions.
- Dossier de personnage en lecture seule pour le témoin.
- Missions 02 à 05 : observation, évaluation confidentielle, rapport et réflexion.
- Sauvegarde en base et reprise ultérieure.
- Administration : création/suppression de comptes, attribution, dossiers, horaires, consultation et export CSV/JSON.
- Distinctions saisies manuellement par le Bureau.
- Politiques Supabase Row Level Security (RLS) pour cloisonner les données.

## 1. Créer Supabase
1. Crée un projet sur https://supabase.com/.
2. Dans Project Settings → API, copie Project URL, anon/publishable key et service_role/secret key.
3. Garde la clé service_role strictement secrète : jamais dans GitHub ni dans le code.
4. Exécute tout `schema.sql` dans Supabase → SQL Editor.

## 2. Créer le premier administrateur
1. Dans Supabase → Authentication → Users, crée un utilisateur pour le Bureau.
2. Copie son UUID.
3. Dans SQL Editor, exécute (en remplaçant les valeurs) :

```sql
insert into public.witness_profiles(user_id,first_name,last_name,email,role)
values ('UUID_DU_COMPTE','Bureau','Executif','EMAIL_ADMIN','admin');
```

## 3. Secrets locaux
Crée `.streamlit/secrets.toml` (ce fichier n'est volontairement pas inclus dans le ZIP) :

```toml
SUPABASE_URL = "https://TON-PROJET.supabase.co"
SUPABASE_ANON_KEY = "TA_CLE_ANON"
SUPABASE_SERVICE_ROLE_KEY = "TA_CLE_SERVICE_ROLE"
```

Puis :

```bash
pip install -r requirements.txt
streamlit run app.py
```

## 4. Déploiement Streamlit Community Cloud
1. Mets les fichiers du projet dans un dépôt GitHub privé.
2. Sur https://share.streamlit.io/, crée une application et choisis le dépôt, la branche et `app.py`.
3. Dans les paramètres de l'application → Secrets, ajoute les trois valeurs au format TOML ci-dessus.
4. Déploie. Ne publie jamais `secrets.toml` ni la clé service_role.

## 5. Créer les témoins
Connecté en administrateur, utilise l'onglet Comptes témoins pour créer chaque compte. Transmets les identifiants individuellement. Puis utilise Dossiers & horaires pour déposer le dossier et définir l'horaire. Le témoin ne peut pas modifier son dossier.

## Sécurité — à vérifier avant l'événement
- Les politiques RLS sont la protection effective des données ; ne les désactive pas.
- La clé service_role est puissante : elle ne doit rester que dans les secrets côté serveur.
- Teste avec deux comptes témoins et un compte admin : chaque témoin doit être incapable de lire le profil, le dossier ou les travaux de l'autre.
- Prévois une procédure de réinitialisation des mots de passe et une politique de suppression des données après l'événement.
- La suppression d'un compte supprime son profil, son dossier et ses travaux liés.
- La mission 05 est un exercice pédagogique et ne constitue jamais le délibéré officiel.

La Mission 01 est un dossier géré par le Bureau et consultable en lecture seule. Les missions 02 à 05 sont enregistrées séparément par témoin.
