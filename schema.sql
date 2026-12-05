create extension if not exists pgcrypto;
create table if not exists public.witness_profiles (
 user_id uuid primary key references auth.users(id) on delete cascade,
 first_name text not null, last_name text not null, email text not null unique,
 role text not null default 'witness' check (role in ('witness','admin')),
 court_name text, character_name text, role_description text, testimony_time text, instructions text,
 created_at timestamptz not null default now()
);
create table if not exists public.witness_dossiers (
 witness_id uuid primary key references public.witness_profiles(user_id) on delete cascade,
 content jsonb not null default '{}'::jsonb, updated_at timestamptz not null default now()
);
create table if not exists public.mission_submissions (
 id uuid primary key default gen_random_uuid(),
 witness_id uuid not null references public.witness_profiles(user_id) on delete cascade,
 mission_code text not null check (mission_code in ('mission_02','mission_03','mission_04','mission_05')),
 payload jsonb not null default '{}'::jsonb, updated_at timestamptz not null default now(),
 unique(witness_id, mission_code)
);
create table if not exists public.portal_settings (
 setting_key text primary key, setting_value jsonb not null default '{}'::jsonb, updated_at timestamptz not null default now()
);
create or replace function public.is_portal_admin() returns boolean language sql security definer set search_path=public stable as $$
 select exists(select 1 from public.witness_profiles where user_id=auth.uid() and role='admin');
$$;
alter table public.witness_profiles enable row level security;
alter table public.witness_dossiers enable row level security;
alter table public.mission_submissions enable row level security;
alter table public.portal_settings enable row level security;
drop policy if exists profile_self_or_admin_select on public.witness_profiles;
create policy profile_self_or_admin_select on public.witness_profiles for select to authenticated using (user_id=auth.uid() or public.is_portal_admin());
drop policy if exists profile_admin_all on public.witness_profiles;
create policy profile_admin_all on public.witness_profiles for all to authenticated using (public.is_portal_admin()) with check (public.is_portal_admin());
drop policy if exists dossier_self_or_admin_select on public.witness_dossiers;
create policy dossier_self_or_admin_select on public.witness_dossiers for select to authenticated using (witness_id=auth.uid() or public.is_portal_admin());
drop policy if exists dossier_admin_write on public.witness_dossiers;
create policy dossier_admin_write on public.witness_dossiers for all to authenticated using (public.is_portal_admin()) with check (public.is_portal_admin());
drop policy if exists submission_self_or_admin_select on public.mission_submissions;
create policy submission_self_or_admin_select on public.mission_submissions for select to authenticated using (witness_id=auth.uid() or public.is_portal_admin());
drop policy if exists submission_self_insert on public.mission_submissions;
create policy submission_self_insert on public.mission_submissions for insert to authenticated with check (witness_id=auth.uid() and mission_code in ('mission_02','mission_03','mission_04','mission_05'));
drop policy if exists submission_self_update on public.mission_submissions;
create policy submission_self_update on public.mission_submissions for update to authenticated using (witness_id=auth.uid() and mission_code in ('mission_02','mission_03','mission_04','mission_05')) with check (witness_id=auth.uid() and mission_code in ('mission_02','mission_03','mission_04','mission_05'));
drop policy if exists submission_admin_all on public.mission_submissions;
create policy submission_admin_all on public.mission_submissions for all to authenticated using (public.is_portal_admin()) with check (public.is_portal_admin());
drop policy if exists settings_admin_only on public.portal_settings;
create policy settings_admin_only on public.portal_settings for all to authenticated using (public.is_portal_admin()) with check (public.is_portal_admin());
-- Après création du premier utilisateur dans Supabase Authentication, créer son profil admin :
-- insert into public.witness_profiles(user_id,first_name,last_name,email,role)
-- values ('UUID_DU_COMPTE','Bureau','Executif','EMAIL_ADMIN','admin');
