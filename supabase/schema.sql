-- AI vs Algorithm advice experiment: Supabase schema
-- Paste into Supabase > SQL Editor > New query > Run.
--
-- Security model
--   * The PsychoPy laptops use the public "anon" key: they can INSERT rows,
--     but cannot read, change or delete anything.
--   * The admin page signs in as a Supabase Auth user: it can READ everything,
--     but cannot change anything. Create that user under
--     Authentication > Users > Add user (email + password, "auto confirm").
--   * Retries are safe: each run has a random session_uid, and a repeated
--     upload of the same rows is silently ignored instead of duplicated.

create table if not exists public.sessions (
  session_uid   uuid primary key,          -- random per run, made by PsychoPy
  participant   text not null,             -- anonymous ID, e.g. "S1-07"
  version       text not null check (version in ('A','B')),
  station       int,
  trust_ai      int  check (trust_ai  between 1 and 7),
  trust_alg     int  check (trust_alg between 1 and 7),
  funnel        text,                      -- "What do you think this study was testing?"
  screen_w      int,
  screen_h      int,
  started_at    timestamptz,
  finished_at   timestamptz,
  psychopy_ver  text,
  created_at    timestamptz not null default now()
);

create table if not exists public.trials (
  id            bigint generated always as identity primary key,
  session_uid   uuid not null,
  participant   text not null,
  version       text not null check (version in ('A','B')),
  station       int,
  trial_n       int  not null check (trial_n between 1 and 8),
  image         text not null,
  true_count    int  not null,
  label         text not null check (label in ('AI','algorithm')),
  advice        int  not null,
  initial_est   int  not null,
  final_est     int  not null,
  woa_raw       real,          -- (final - initial) / (advice - initial); null if initial = advice
  woa           real,          -- woa_raw capped to 0..1 (the DV)
  initial_rt_s  real,          -- seconds to enter the initial estimate
  final_rt_s    real,          -- seconds to enter the final estimate
  created_at    timestamptz not null default now(),
  unique (session_uid, trial_n)
);

create index if not exists trials_session_idx on public.trials (session_uid);

alter table public.sessions enable row level security;
alter table public.trials   enable row level security;

-- Laptops (anon key): insert only.
drop policy if exists "laptops insert sessions" on public.sessions;
create policy "laptops insert sessions" on public.sessions
  for insert to anon with check (true);

drop policy if exists "laptops insert trials" on public.trials;
create policy "laptops insert trials" on public.trials
  for insert to anon with check (true);

-- Admin page (signed-in user): read only.
drop policy if exists "admin reads sessions" on public.sessions;
create policy "admin reads sessions" on public.sessions
  for select to authenticated using (true);

drop policy if exists "admin reads trials" on public.trials;
create policy "admin reads trials" on public.trials
  for select to authenticated using (true);
