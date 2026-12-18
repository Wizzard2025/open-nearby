-- Staff (admin, superadmin) are not limited: they correct many places in a row, from anywhere.
-- Members keep the limits: one check-in / diet mark per shop per 30 min, per parking spot per 15 min, 60 writes an hour.
create or replace function public.enforce_write_limits() returns trigger
language plpgsql security definer set search_path to 'public' as $function$
declare uid uuid := auth.uid(); n int; j jsonb := to_jsonb(new);
begin
  if public.is_admin() then return new; end if;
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
