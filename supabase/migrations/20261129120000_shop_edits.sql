-- Staff edits of any shop on the map, including the built-in ones (OpenStreetMap, chain lists): name, kind, hours,
-- phone and website, laid over the shop's own data by the app. One row per shop; removing it restores the data.

create table if not exists public.shop_edits (
  shop_id text primary key check (char_length(shop_id) between 1 and 64),
  lat double precision not null check (lat between 29 and 34),
  lon double precision not null check (lon between 34 and 36),
  name text check (char_length(btrim(name)) between 1 and 80),
  cat text check (cat in ('food', 'shop', 'eat', 'bakery', 'pharmacy', 'fuel', 'atm')),
  opening_hours text check (char_length(opening_hours) between 1 and 200),
  phone text check (phone ~ '^[0-9+*#() -]{3,30}$'),
  website text check (char_length(website) <= 300 and website ~ '^https?://[^[:space:]<>"'']+$'),
  updated_by uuid references auth.users (id) on delete set null,
  updated_at timestamptz not null default now(),
  check (coalesce(name, cat, opening_hours, phone, website) is not null)
);

-- Who and when come from the session, never from the client.
create or replace function public.shop_edits_stamp() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  new.updated_by := auth.uid();
  new.updated_at := now();
  return new;
end
$$;
revoke execute on function public.shop_edits_stamp() from public, anon, authenticated;
drop trigger if exists shop_edits_stamp on public.shop_edits;
create trigger shop_edits_stamp before insert or update on public.shop_edits
  for each row execute function public.shop_edits_stamp();

alter table public.shop_edits enable row level security;
revoke all on public.shop_edits from anon, authenticated;
grant select (shop_id, lat, lon, name, cat, opening_hours, phone, website, updated_at) on public.shop_edits to anon, authenticated;
grant insert (shop_id, lat, lon, name, cat, opening_hours, phone, website),
  -- An upsert (insert … on conflict do update) also sets shop_id, so it is in the update grant too.
  update (shop_id, lat, lon, name, cat, opening_hours, phone, website), delete on public.shop_edits to authenticated;
drop policy if exists "read shop_edits" on public.shop_edits;
create policy "read shop_edits" on public.shop_edits for select to anon, authenticated using (true);
drop policy if exists "staff add shop_edits" on public.shop_edits;
create policy "staff add shop_edits" on public.shop_edits for insert to authenticated with check ((select public.is_admin()));
drop policy if exists "staff change shop_edits" on public.shop_edits;
create policy "staff change shop_edits" on public.shop_edits for update to authenticated
  using ((select public.is_admin())) with check ((select public.is_admin()));
drop policy if exists "staff remove shop_edits" on public.shop_edits;
create policy "staff remove shop_edits" on public.shop_edits for delete to authenticated using ((select public.is_admin()));
create index if not exists shop_edits_lat_lon on public.shop_edits (lat, lon);

-- ---------- area read: also the staff edits ----------
create or replace function public.community_area(s double precision, w double precision, n double precision, e double precision)
returns jsonb language sql stable set search_path to 'public' as $function$
  select case when n - s > 0.4 or e - w > 0.4 then '{}'::jsonb else jsonb_build_object(
    'places', coalesce((select jsonb_agg(p) from (select id, lat, lon, name, cat, opening_hours, phone from public.places
        where not hidden and lat between s and n and lon between w and e limit 500) p), '[]'::jsonb),
    'fixes', coalesce((select jsonb_agg(f) from (select shop_id, opening_hours, created_at from public.hours_fixes
        where lat between s and n and lon between w and e and created_at > now() - interval '180 days' order by created_at desc limit 500) f), '[]'::jsonb),
    'checkins', coalesce((select jsonb_agg(c) from (select id, shop_id, status, created_at from public.checkins
        where lat between s and n and lon between w and e and created_at > now() - interval '3 hours' order by created_at desc limit 1000) c), '[]'::jsonb),
    'parking', coalesce((select jsonb_agg(k) from (select id, parking_id, status, created_at from public.parking_reports
        where lat between s and n and lon between w and e and created_at > now() - interval '12 hours' order by created_at desc limit 1000) k), '[]'::jsonb),
    'hidden', coalesce((select jsonb_agg(h.shop_id) from (select shop_id from public.hidden_shops
        where lat between s and n and lon between w and e limit 1000) h), '[]'::jsonb),
    'edits', coalesce((select jsonb_agg(x) from (select shop_id, name, cat, opening_hours, phone, website, updated_at
        from public.shop_edits where lat between s and n and lon between w and e limit 1000) x), '[]'::jsonb)
  ) end
$function$;
