-- A stable order for the area's staff edits: when an area has more than the page of 1000, the same newest ones come back
-- each time (the app does not take a full page's missing edits as undone).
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
        from public.shop_edits where lat between s and n and lon between w and e order by updated_at desc, shop_id limit 1000) x), '[]'::jsonb)
  ) end
$function$;
