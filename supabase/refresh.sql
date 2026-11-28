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
