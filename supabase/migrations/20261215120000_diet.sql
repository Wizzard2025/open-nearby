-- Kashrut and vegetarian marks for places to eat.
--  * Staff set them in their edit of a shop (shop_edits.kosher, shop_edits.veg), like the other details.
--  * Members report them from the shop card (diet_reports). The app shows the latest report of each kind, and a
--    staff edit wins over reports.
-- kosher: 'yes' (kosher), 'meat', 'dairy' (kosher meat / kosher dairy), 'no' (not kosher).
-- veg:    'vegetarian', 'vegan', 'no' (neither).

-- ---------- staff ----------
alter table public.shop_edits add column if not exists kosher text check (kosher in ('yes', 'meat', 'dairy', 'no'));
alter table public.shop_edits add column if not exists veg text check (veg in ('vegetarian', 'vegan', 'no'));
alter table public.shop_edits drop constraint if exists shop_edits_check;
alter table public.shop_edits add constraint shop_edits_check
  check (coalesce(name, cat, opening_hours, phone, website, kosher, veg) is not null);
grant select (kosher, veg) on public.shop_edits to anon, authenticated;
grant insert (kosher, veg), update (kosher, veg) on public.shop_edits to authenticated;

-- ---------- members ----------
create table if not exists public.diet_reports (
  id uuid primary key default gen_random_uuid(),
  shop_id text not null check (char_length(shop_id) between 1 and 64),
  lat double precision not null check (lat between 29 and 34),
  lon double precision not null check (lon between 34 and 36),
  kosher text check (kosher in ('yes', 'meat', 'dairy', 'no')),
  veg text check (veg in ('vegetarian', 'vegan', 'no')),
  check (kosher is not null or veg is not null),
  created_by uuid not null default auth.uid() references auth.users (id) on delete cascade,
  created_at timestamptz not null default now()
);
create index if not exists diet_reports_lat_lon on public.diet_reports (lat, lon);
alter table public.diet_reports enable row level security;
revoke all on public.diet_reports from anon, authenticated;
-- Who reported is not public: the area read returns the marks only.
grant select (id, shop_id, lat, lon, kosher, veg, created_at) on public.diet_reports to anon, authenticated;
grant insert (shop_id, lat, lon, kosher, veg), delete on public.diet_reports to authenticated;
drop policy if exists "read diet_reports" on public.diet_reports;
create policy "read diet_reports" on public.diet_reports for select to anon, authenticated using (true);
drop policy if exists "add diet_reports" on public.diet_reports;
create policy "add diet_reports" on public.diet_reports for insert to authenticated
  with check ((select public.is_member()) and created_by = (select auth.uid()));
drop policy if exists "delete own diet_reports" on public.diet_reports;
create policy "delete own diet_reports" on public.diet_reports for delete to authenticated
  using ((select public.is_member()) and created_by = (select auth.uid()));
drop policy if exists "staff delete diet_reports" on public.diet_reports;
create policy "staff delete diet_reports" on public.diet_reports for delete to authenticated using ((select public.is_admin()));

-- Same limits as the other reports: one mark per shop every 30 minutes, 60 writes an hour in all.
create or replace function public.enforce_write_limits() returns trigger
language plpgsql security definer set search_path to 'public' as $function$
declare uid uuid := auth.uid(); n int; j jsonb := to_jsonb(new);
begin
  if tg_table_name = 'checkins' then
    if exists (select 1 from public.checkins where created_by = uid and shop_id = j->>'shop_id' and created_at > now() - interval '30 minutes') then
      raise exception 'too_soon' using errcode = 'P0001';
    end if;
  elsif tg_table_name = 'parking_reports' then
    if exists (select 1 from public.parking_reports where created_by = uid and parking_id = j->>'parking_id' and created_at > now() - interval '15 minutes') then
      raise exception 'too_soon' using errcode = 'P0001';
    end if;
  elsif tg_table_name = 'diet_reports' then
    if exists (select 1 from public.diet_reports where created_by = uid and shop_id = j->>'shop_id' and created_at > now() - interval '30 minutes') then
      raise exception 'too_soon' using errcode = 'P0001';
    end if;
  end if;
  select (select count(*) from public.checkins where created_by = uid and created_at > now() - interval '1 hour')
       + (select count(*) from public.parking_reports where created_by = uid and created_at > now() - interval '1 hour')
       + (select count(*) from public.hours_fixes where created_by = uid and created_at > now() - interval '1 hour')
       + (select count(*) from public.places where created_by = uid and created_at > now() - interval '1 hour')
       + (select count(*) from public.diet_reports where created_by = uid and created_at > now() - interval '1 hour')
    into n;
  if n >= 60 then raise exception 'rate_limited' using errcode = 'P0001'; end if;
  return new;
end $function$;
drop trigger if exists limit_diet on public.diet_reports;
create trigger limit_diet before insert on public.diet_reports for each row execute function public.enforce_write_limits();

-- ---------- area read: staff edits carry kosher/veg; the members' marks of the last year ----------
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
    'edits', coalesce((select jsonb_agg(x) from (select shop_id, lat, lon, name, cat, opening_hours, phone, website, kosher, veg,
        updated_at, hours_at
        from public.shop_edits where lat between s and n and lon between w and e order by updated_at desc, shop_id limit 1000) x), '[]'::jsonb),
    'diets', coalesce((select jsonb_agg(d) from (select id, shop_id, kosher, veg, created_at from public.diet_reports
        where lat between s and n and lon between w and e and created_at > now() - interval '365 days' order by created_at desc limit 1000) d), '[]'::jsonb)
  ) end
$function$;
