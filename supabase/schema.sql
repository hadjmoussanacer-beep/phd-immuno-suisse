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
