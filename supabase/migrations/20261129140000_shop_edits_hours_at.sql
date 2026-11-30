-- When a staff edit's hours last changed, apart from updated_at: changing only the phone must not make old staff hours
-- newer than a visitor's later hours fix (the app compares the two by time).
alter table public.shop_edits add column if not exists hours_at timestamptz;
-- The backfill must not run the stamp trigger, which would replace each edit's author and time.
alter table public.shop_edits disable trigger shop_edits_stamp;
update public.shop_edits set hours_at = updated_at where hours_at is null and opening_hours is not null;
alter table public.shop_edits enable trigger shop_edits_stamp;
grant select (hours_at) on public.shop_edits to anon, authenticated;

create or replace function public.shop_edits_stamp() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
  new.updated_by := auth.uid();
  new.updated_at := now();
  if tg_op = 'INSERT' or new.opening_hours is distinct from old.opening_hours then
    new.hours_at := case when new.opening_hours is null then null else now() end;
  else
    new.hours_at := old.hours_at;
  end if;
  return new;
end
$$;
revoke execute on function public.shop_edits_stamp() from public, anon, authenticated;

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
    'edits', coalesce((select jsonb_agg(x) from (select shop_id, lat, lon, name, cat, opening_hours, phone, website, updated_at, hours_at
        from public.shop_edits where lat between s and n and lon between w and e limit 1000) x), '[]'::jsonb)
  ) end
$function$;
