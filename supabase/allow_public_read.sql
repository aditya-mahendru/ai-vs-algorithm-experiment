-- NOT USED: the admin page signs in (and stays signed in) instead.
-- Kept only in case you want a login-free admin page later.
--
-- Lets the admin page read results WITHOUT a login.
-- Trade-off: anyone who has the project URL + publishable key (it is in
-- config.json on every station laptop) can read all responses. The data is
-- anonymous (IDs, numbers, funnel answers). Writes stay insert-only; nobody
-- can change or delete rows with the publishable key.
-- Run once in Supabase > SQL Editor.

drop policy if exists "public reads sessions" on public.sessions;
create policy "public reads sessions" on public.sessions
  for select to anon using (true);

drop policy if exists "public reads trials" on public.trials;
create policy "public reads trials" on public.trials
  for select to anon using (true);

-- To go back to login-only reading:
--   drop policy "public reads sessions" on public.sessions;
--   drop policy "public reads trials"   on public.trials;
