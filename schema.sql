-- Printer status table for the lab dashboard.
-- Run once on a new Supabase project, in the SQL Editor.

create table printers (
  name          text primary key,
  status        text not null,
  start_time    timestamptz,
  minutes_left  integer,
  finish_time   timestamptz,
  error         text,
  last_seen     timestamptz,
  bay           integer,
  position      integer,
  updated_at    timestamptz default now()
);

-- Who may use the table at all
grant select, insert, update on public.printers to service_role;  -- collector
grant select on public.printers to anon;                           -- public page

-- Which rows: the public can only read
alter table printers enable row level security;

create policy "Anyone can read printer status"
  on printers for select
  to anon
  using (true);

-- Refresh updated_at on every update
create extension if not exists moddatetime schema extensions;

create trigger set_updated_at
  before update on printers
  for each row
  execute procedure extensions.moddatetime(updated_at);