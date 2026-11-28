-- ============================================================================
-- PhD Immuno Suisse : à coller UNE fois dans Supabase > SQL Editor > New query, puis « Run ».
-- Avant d'exécuter : remplacez VOTRE_EMAIL@EXEMPLE.COM (dernière ligne) par l'e-mail de votre futur compte.
-- Ce script ne contient aucun secret. Il peut être relancé sans risque (idempotent).
-- ============================================================================
-- Schéma Supabase de PhD Immuno Suisse (exécuté une fois : SQL Editor ou API de gestion).
-- Données personnelles (favoris, notes, candidatures) : chaque utilisateur ne voit que ses lignes (RLS).

create table if not exists public.user_tracking (
  user_id    uuid not null references auth.users(id) on delete cascade,
  item_id    text not null,
  data       jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now(),
  primary key (user_id, item_id)
);
alter table public.user_tracking enable row level security;
drop policy if exists "tracking_own" on public.user_tracking;
create policy "tracking_own" on public.user_tracking for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

create table if not exists public.push_subscriptions (
  id           bigserial primary key,
  user_id      uuid not null references auth.users(id) on delete cascade,
  endpoint     text not null unique,
  subscription jsonb not null,
  min_score    int not null default 50,
  user_agent   text,
  created_at   timestamptz not null default now()
);
alter table public.push_subscriptions enable row level security;
drop policy if exists "push_own" on public.push_subscriptions;
create policy "push_own" on public.push_subscriptions for all
  using (auth.uid() = user_id) with check (auth.uid() = user_id);

-- Copie en ligne des offres (écrite par la collecte avec la clé service_role ; lecture publique).
create table if not exists public.offers (
  id          text primary key,
  status      text not null,
  title       text not null,
  institution text,
  deadline    date,
  score       int,
  data        jsonb not null,
  first_seen  timestamptz,
  updated_at  timestamptz not null default now()
);
alter table public.offers enable row level security;
drop policy if exists "offers_read" on public.offers;
create policy "offers_read" on public.offers for select using (true);

-- Droits explicites (requis pour l'API REST sur les projets Supabase récents)
grant usage on schema public to anon, authenticated, service_role;
grant select, insert, update, delete on public.user_tracking to authenticated;
grant select, insert, update, delete on public.push_subscriptions to authenticated;
grant usage, select on sequence public.push_subscriptions_id_seq to authenticated;
grant select on public.offers to anon, authenticated;
grant all on public.user_tracking, public.push_subscriptions, public.offers to service_role;
grant usage, select on sequence public.push_subscriptions_id_seq to service_role;

-- Bouton « Actualiser maintenant » en ligne, sans fonction Edge :
-- un utilisateur connecté insère une ligne dans refresh_requests (RLS) ; un déclencheur SECURITY DEFINER appelle
-- l'API GitHub (workflow_dispatch) via pg_net avec un jeton stocké chiffré dans Supabase Vault.
-- Secrets Vault attendus : github_dispatch_token, github_repo (ex. utilisateur/phd-immuno-suisse), refresh_allowed_emails.

create extension if not exists pg_net with schema extensions;

create table if not exists public.refresh_requests (
  id         bigserial primary key,
  user_id    uuid not null default auth.uid() references auth.users(id) on delete cascade,
  created_at timestamptz not null default now(),
  status     text not null default 'reçue',
  request_id bigint
);
alter table public.refresh_requests enable row level security;
drop policy if exists "refresh_insert_own" on public.refresh_requests;
create policy "refresh_insert_own" on public.refresh_requests for insert to authenticated with check (auth.uid() = user_id);
drop policy if exists "refresh_select_own" on public.refresh_requests;
create policy "refresh_select_own" on public.refresh_requests for select to authenticated using (auth.uid() = user_id);
grant select, insert on public.refresh_requests to authenticated;
grant usage, select on sequence public.refresh_requests_id_seq to authenticated;
grant all on public.refresh_requests to service_role;

create or replace function public.dispatch_refresh() returns trigger
language plpgsql security definer set search_path = public, extensions as $$
declare
  tok text; repo text; allowed text; mail text; rid bigint;
begin
  select decrypted_secret into tok from vault.decrypted_secrets where name = 'github_dispatch_token';
  select decrypted_secret into repo from vault.decrypted_secrets where name = 'github_repo';
  select decrypted_secret into allowed from vault.decrypted_secrets where name = 'refresh_allowed_emails';
  select lower(email) into mail from auth.users where id = new.user_id;
  if tok is null or repo is null then
    new.status := 'non configuré'; return new;
  end if;
  if allowed is not null and allowed <> '' and position(mail in lower(allowed)) = 0 then
    new.status := 'refusée (utilisateur non autorisé)'; return new;
  end if;
  if exists (select 1 from public.refresh_requests r where r.status = 'envoyée' and r.created_at > now() - interval '5 minutes') then
    new.status := 'ignorée (déjà lancée il y a moins de 5 min)'; return new;
  end if;
  select net.http_post(
    url := 'https://api.github.com/repos/' || repo || '/actions/workflows/collecte.yml/dispatches',
    body := '{"ref":"main"}'::jsonb,
    headers := jsonb_build_object('Authorization', 'Bearer ' || tok, 'Accept', 'application/vnd.github+json',
                                  'User-Agent', 'phd-immuno-refresh', 'Content-Type', 'application/json')
  ) into rid;
  new.status := 'envoyée'; new.request_id := rid;
  return new;
end $$;
revoke all on function public.dispatch_refresh() from public, anon, authenticated;

drop trigger if exists trg_dispatch_refresh on public.refresh_requests;
create trigger trg_dispatch_refresh before insert on public.refresh_requests
  for each row execute function public.dispatch_refresh();

-- Paramètres du bouton « Actualiser maintenant » (stockés chiffrés dans Supabase Vault)
delete from vault.secrets where name in ('github_repo','refresh_allowed_emails');
select vault.create_secret('hadjmoussanacer-beep/phd-immuno-suisse', 'github_repo');
select vault.create_secret(lower('hadjmoussanacer@gmail.com'), 'refresh_allowed_emails');
