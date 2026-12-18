// Tests for hours.js, the staff hours picker's model: TZ=Asia/Jerusalem node --test tests/hours.test.js
// opening_hours.js and SunCalc are loaded the way the page loads them (as globals), so no packages are needed.
'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const Hours = require('../hours.js');

const ctx = vm.createContext({ console });
ctx.window = ctx;
for (const f of ['suncalc.js', 'opening_hours.js']) {
  vm.runInContext(fs.readFileSync(path.join(__dirname, '..', 'vendor', f), 'utf8'), ctx);
}
// As the app's parseHours: coordinates as strings (as numbers, opening_hours.js leaves sunset at 18:00).
const NOM = { lat: '32.84', lon: '35.07', address: { country_code: 'il', state: '' } };
function parse(s) {
  try { return new ctx.opening_hours(s, NOM, { mode: 0, tag_key: 'opening_hours' }); } catch { return null; }
}
const read = (s) => Hours.fromOH(parse(s), parse);
const roundTrip = (s) => { const w = read(s); return w && Hours.toOSM(w); };
const open = (...r) => ({ m: 'open', r });
const closed = { m: 'closed', r: [] };

test('a usual Israeli week reads into days and back', () => {
  const w = read('Su-Th 08:00-20:00; Fr 08:00-14:00; Sa off');
  assert.deepEqual(w, [0, 1, 2, 3, 4].map(() => open([480, 1200])).concat([open([480, 840]), closed]));
  assert.equal(Hours.toOSM(w), 'Su-Th 08:00-20:00; Fr 08:00-14:00');
});

test('24/7, all-day days and a split day', () => {
  assert.equal(roundTrip('24/7'), '24/7');
  assert.equal(roundTrip('Mo-Su 00:00-24:00'), '24/7');
  assert.equal(roundTrip('Su-Th 00:00-24:00; Fr 00:00-14:00'), 'Su-Th 00:00-24:00; Fr 00:00-14:00');
  assert.equal(roundTrip('Su-Th 08:00-13:00,16:00-19:00; Fr 08:00-13:00'), 'Su-Th 08:00-13:00,16:00-19:00; Fr 08:00-13:00');
});

test('a range past midnight stays one range of its evening', () => {
  assert.equal(roundTrip('Mo-Su 06:00-02:00'), 'Mo-Su 06:00-02:00');
  assert.equal(roundTrip('Sa 20:00-24:00; Su 00:00-02:00'), 'Sa 20:00-02:00');
  assert.deepEqual(read('Mo-Su 06:00-02:00')[6], open([360, 120]));
});

test('the next day\'s own rule does not cut the evening before short', () => {
  const w = Hours.emptyWeek();
  w[5] = open([1200, 120]);                                  // Friday 20:00 - Saturday 02:00
  w[6] = open([600, 840]);                                   // Saturday 10:00-14:00
  const s = Hours.toOSM(w);
  assert.equal(s, 'Fr 20:00-02:00, Sa 10:00-14:00');
  const sat = parse(s).getOpenIntervals(new Date(2026, 10, 14), new Date(2026, 10, 15));
  assert.equal(sat.length, 2);
  assert.equal(sat[0][1].getHours(), 2);                     // open until 02:00 on Saturday
  assert.deepEqual(read(s), w);
});

test('hours that change with the season or have unknown times are not offered as days', () => {
  assert.equal(read('Su-Th 07:00-23:00; Fr 07:00-(sunset-00:30); Sa (sunset+00:30)-23:00'), null);
  assert.equal(read('Jun-Aug Mo-Fr 08:00-20:00; Sep-May Mo-Fr 08:00-18:00'), null);
  assert.equal(read('12:00+'), null);
  assert.equal(read('Mo-Su 08:00-12:00,13:00-15:00,16:00-20:00'), null);   // three ranges a day
  assert.equal(Hours.fromOH(null, parse), null);
});

test('hours with month, date, week, year rules or comments are not offered as days (they would be lost)', () => {
  for (const s of ['Mo-Su 08:00-20:00; Jan Mo-Su 10:00-16:00', 'Mo-Su 08:00-20:00; Dec 25 off',
    'Mo-Su 08:00-20:00; week 10-12 off', 'Mo-Su 08:00-20:00; 2028 Mo-Su 09:00-10:00', 'Mo-Su 08:00-20:00; easter off',
    'Mo-Su 08:00-20:00; SH off', 'Mo-Fr 08:00-20:00; Aug off', 'Su-Th 08:00-17:00; Sa[2] 10:00-14:00',
    'week 01-20 Mo 10:00-12:00', 'Dec-Feb Mo-Fr 08:00-16:00; Mar-Nov Mo-Fr 08:00-18:00',
    'Mo-Fr 08:00-20:00 open "kitchen closes 19:00"']) {
    assert.equal(read(s), null, s);
  }
  // A rule for every month is the same all year, so it still fits.
  assert.equal(roundTrip('Jan-Dec Mo-Su 08:00-20:00'), 'Mo-Su 08:00-20:00');
});

test('days that cannot be saved are reported', () => {
  const w = Hours.emptyWeek();
  assert.equal(Hours.weekError(w), null);
  w[2] = open([480, 480]);
  assert.deepEqual(Hours.weekError(w), { day: 2, key: 'hpErrTime' });
  w[2] = open([480, 840], [800, 1000]);
  assert.deepEqual(Hours.weekError(w), { day: 2, key: 'hpErrOverlap' });
  w[2] = open([480, null]);
  assert.deepEqual(Hours.weekError(w), { day: 2, key: 'hpErrTime' });
  w[2] = { m: 'open', r: [] };
  assert.deepEqual(Hours.weekError(w), { day: 2, key: 'hpErrEmpty' });
});

test('an evening until midnight and days that are not next to each other', () => {
  const w = Hours.emptyWeek();
  w[0] = open([1080, 0]);                                    // "18:00 - 00:00" in the time inputs
  w[2] = open([1080, 0]);
  assert.equal(Hours.toOSM(w), 'Su,Tu 18:00-24:00');
  assert.equal(Hours.toOSM(Hours.emptyWeek()), 'off');
  assert.ok(parse(Hours.toOSM(w)));
});

test('every generated string parses and reads back to the same week', () => {
  const weeks = [Hours.PRESETS.il(), Hours.PRESETS.allDay(),
    [open([420, 1380]), open([420, 1380]), open([420, 1380]), open([420, 1380]), open([420, 60]), open([420, 900]), open([1260, 120])],
    [closed, open([540, 780], [960, 1200]), closed, open([540, 780], [960, 1200]), closed, closed, { m: '24', r: [] }]];
  for (const w of weeks) {
    const s = Hours.toOSM(w);
    assert.ok(s.length <= 200, s);
    assert.deepEqual(read(s), w, s);
  }
});

test('times typed in the picker', () => {
  assert.equal(Hours.parseTime('08:30'), 510);
  assert.equal(Hours.parseTime('8:05'), 485);
  assert.equal(Hours.parseTime('24:00'), 1440);
  assert.equal(Hours.parseTime('24:30'), null);
  assert.equal(Hours.parseTime(''), null);
  assert.equal(Hours.parseTime('7pm'), null);
});
