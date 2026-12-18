/* The staff hours picker's model: a week of days, each closed, open all day or open in one or two ranges, turned into
   an OSM opening_hours string and read back from one. No DOM here, so it can be tested on its own (tests/hours.test.js).
   A day is { m: 'closed' | '24' | 'open', r: [[from, to], ...] } with times in minutes after midnight; a range that ends
   at or before its start runs past midnight into the next day (18:00-02:00), as in OSM. */
'use strict';
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) { module.exports = api; } else { root.Hours = api; }
}(typeof self === 'undefined' ? globalThis : self, () => {
  const DAYS = ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'];
  const DAY = 1440, MAX_RANGES = 2;
  // Two Sundays in different seasons: hours that differ between them (sunset, summer hours) do not fit one week.
  const REF_WEEKS = [[2026, 10, 8], [2026, 5, 7]];
  // A whole year from the first reference week, so that month, week-number and date rules (Jan, Dec 25, week 10)
  // show up when the hours are compared. Rules for a given year, Easter or holidays, and comments ("kitchen until 19"),
  // which no week can show, are refused outright (NOT_A_WEEK).
  const YEAR_FROM = [2026, 10, 1], YEAR_DAYS = 372;
  const NOT_A_WEEK = /\b\d{4}\b|easter|\b[PS]H\b|"/i;

  const pad = (n) => String(n).padStart(2, '0');
  const fmt = (m) => pad(Math.floor(m / 60)) + ':' + pad(m % 60);
  // "08:30" -> 510; null when it is not a time.
  function parseTime(s) {
    const m = /^(\d{1,2}):(\d{2})$/.exec(String(s || '').trim());
    if (!m) { return null; }
    const h = Number(m[1]), mi = Number(m[2]);
    return h <= 24 && mi < 60 && h * 60 + mi <= DAY ? h * 60 + mi : null;
  }
  const closed = () => ({ m: 'closed', r: [] });
  const emptyWeek = () => DAYS.map(closed);
  const copyDay = (d) => ({ m: d.m, r: d.r.map((x) => [x[0], x[1]]) });

  // A range as minutes from the start of its day, the end past 1440 when it runs into the next day.
  const span = ([a, b]) => [a, b > a ? b : b + DAY];
  // Why a day cannot be saved, or null: a range needs two different times, and ranges must not overlap.
  function dayError(d) {
    if (d.m !== 'open') { return null; }
    if (!d.r.length) { return 'hpErrEmpty'; }
    if (d.r.some(([a, b]) => a == null || b == null || a === b || a >= DAY)) { return 'hpErrTime'; }
    const s = d.r.map(span).sort((x, y) => x[0] - y[0]);
    for (let i = 1; i < s.length; i++) { if (s[i][0] < s[i - 1][1]) { return 'hpErrOverlap'; } }
    return null;
  }
  // The first day that cannot be saved, as { day, key }, or null.
  function weekError(week) {
    for (let i = 0; i < 7; i++) { const key = dayError(week[i]); if (key) { return { day: i, key }; } }
    return null;
  }

  // Consecutive days (Su..Sa order) as OSM day ranges: [0,1,2,4] -> "Su-Tu,Th".
  function dayList(idx) {
    const runs = [];
    for (const i of idx) {
      const last = runs.at(-1);
      if (last?.[1] === i - 1) { last[1] = i; } else { runs.push([i, i]); }
    }
    return runs.map(([a, b]) => (a === b ? DAYS[a] : DAYS[a] + '-' + DAYS[b])).join(',');
  }
  function daySpec(d) {
    if (d.m === '24') { return '00:00-24:00'; }
    if (d.m !== 'open') { return null; }
    return d.r.map(span).sort((x, y) => x[0] - y[0]).map(([a, b]) => fmt(a) + '-' + fmt(b > DAY ? b - DAY : b)).join(',');
  }
  // The week as an opening_hours string. Closed days are left out (OSM: not listed = closed). A rule after ";" replaces
  // everything earlier rules say about its days, including the previous evening's range that runs past midnight into
  // them ("Fr 20:00-02:00; Sa 10:00-14:00" is closed on Saturday 00:00-02:00), so with such a range the rules are
  // joined as additional rules (", "), which add to each other instead.
  function toOSM(week) {
    if (week.every((d) => d.m === '24')) { return '24/7'; }
    const groups = new Map();
    week.forEach((d, i) => {
      const s = daySpec(d);
      if (s) { if (!groups.has(s)) { groups.set(s, []); } groups.get(s).push(i); }
    });
    if (!groups.size) { return 'off'; }
    if (groups.size === 1 && [...groups.values()][0].length === 7) { return 'Mo-Su ' + [...groups.keys()][0]; }
    const overnight = week.some((d) => d.m === 'open' && d.r.some(([a, b]) => b <= a));
    return [...groups.entries()].sort((a, b) => a[1][0] - b[1][0]).map(([s, idx]) => dayList(idx) + ' ' + s)
      .join(overnight ? ', ' : '; ');
  }

  // The open time of each day of the week that starts on `sunday` (local time), from opening_hours.js intervals.
  function weekFromIntervals(oh, [y, mo, d]) {
    const at = (n) => new Date(y, mo, d + n);
    const iv = Array.from(oh.getOpenIntervals(at(-1), at(8)));
    if (iv.some((x) => x[2])) { return null; }                 // "unknown" times (open end, "on appointment")
    const segs = [];
    for (let i = 0; i < 7; i++) {
      const a = at(i), b = at(i + 1), mins = (x) => Math.round((x - a) / 60000);
      segs.push(iv.filter(([f, t]) => t > a && f < b).map(([f, t]) => [Math.max(0, mins(f)), Math.min(DAY, mins(t))]));
    }
    return segs;
  }
  const allDay = (segs) => segs.length === 1 && segs[0][0] === 0 && segs[0][1] === DAY;
  // Whether a day's last range (ending at midnight, started after it) goes on into the next day's first one.
  function runsOn(cur, next) {
    const last = cur.at(-1);
    if (last?.[1] !== DAY || last[0] === 0) { return false; }
    return next.length > 0 && next[0][0] === 0 && !allDay(next);
  }
  // Day segments clipped at midnight -> picker days, joining an evening that runs to midnight with the next morning.
  function daysFromSegments(segs) {
    const s = segs.map((x) => x.map((r) => [r[0], r[1]]));
    const week = [];
    for (let i = 0; i < 7; i++) {
      const cur = s[i], next = s[(i + 1) % 7];
      if (allDay(cur)) { week.push({ m: '24', r: [] }); continue; }
      if (runsOn(cur, next)) { cur.at(-1)[1] = next.shift()[1]; }   // 18:00-24:00 + 00:00-02:00 -> 18:00-02:00
      week.push(cur.length ? { m: 'open', r: cur } : closed());
    }
    // A morning taken by the evening before (Sunday's by Saturday's) leaves that day without ranges: closed.
    return week.map((d) => (d.m === 'open' && !d.r.length ? closed() : d));
  }
  const toMinutes = (r) => r.map(([a, b]) => [a, b === DAY ? DAY : b % DAY]);
  function normalizeWeek(week) {
    return week.map((d) => (d.m === 'open' ? { m: 'open', r: toMinutes(d.r) } : { m: d.m, r: [] }));
  }
  // The picker week for an opening_hours object, or null when the hours do not fit it: they change between the seasons
  // (sunset, summer hours) or on given dates (Jan, Dec 25, 2028, PH), have comments or unknown times, more than two
  // ranges a day, or do not come back from toOSM open at the same times all year.
  function fromOH(oh, parse) {
    if (!oh) { return null; }
    try { if (!oh.isWeekStable() || NOT_A_WEEK.test(oh.prettifyValue())) { return null; } } catch { return null; }
    let weeks;
    try { weeks = REF_WEEKS.map((w) => weekFromIntervals(oh, w)); } catch { return null; }
    if (weeks.some((w) => !w)) { return null; }
    const [a, b] = weeks.map((w) => normalizeWeek(daysFromSegments(w)));
    if (JSON.stringify(a) !== JSON.stringify(b)) { return null; }
    if (a.some((d) => d.r.length > MAX_RANGES) || weekError(a)) { return null; }
    if (parse && !sameHours(parse(toOSM(a)), oh)) { return null; }
    return a;
  }
  // The open times of a whole year as [start, end] in ms, touching ranges joined; null when some times are unknown.
  function yearIntervals(oh) {
    const [y, mo, d] = YEAR_FROM, out = [];
    for (const [a, b, unknown] of Array.from(oh.getOpenIntervals(new Date(y, mo, d), new Date(y, mo, d + YEAR_DAYS)))) {
      if (unknown) { return null; }
      const last = out.at(-1);
      if (last?.[1] === +a) { last[1] = +b; } else { out.push([+a, +b]); }
    }
    return out;
  }
  // Whether two opening_hours objects are open at the same times all year.
  function sameHours(x, y) {
    if (!x || !y) { return false; }
    try {
      const a = yearIntervals(x);
      return a !== null && JSON.stringify(a) === JSON.stringify(yearIntervals(y));
    } catch { return false; }
  }

  // Ready-made weeks for the quick buttons.
  const range = (a, b) => ({ m: 'open', r: [[a, b]] });
  const PRESETS = {
    il: () => [0, 1, 2, 3, 4].map(() => range(480, 1200)).concat([range(480, 840), closed()]),   // Su-Th 8-20, Fr 8-14
    allDay: () => DAYS.map(() => ({ m: '24', r: [] })),
  };

  return { DAYS, DAY, MAX_RANGES, fmt, parseTime, emptyWeek, copyDay, dayError, weekError, toOSM, fromOH, sameHours, PRESETS };
}));
