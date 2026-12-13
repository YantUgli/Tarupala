/**
 * Shared display formatting (Bahasa Indonesia). Rules mirror whatsapp/templates.py
 * (fmt_dec, fmt_num, fmt_date, fmt_range) so the dashboard and WhatsApp text agree.
 * Times are stored in UTC and shown in the cooperative's zone (default Asia/Jakarta).
 */

export const MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"];
export const MONTHS_LONG = [
  "Januari", "Februari", "Maret", "April", "Mei", "Juni",
  "Juli", "Agustus", "September", "Oktober", "November", "Desember",
];
export const DEFAULT_TZ = "Asia/Jakarta";

const TZ_ABBR: Record<string, string> = {
  "Asia/Jakarta": "WIB",
  "Asia/Pontianak": "WIB",
  "Asia/Makassar": "WITA",
  "Asia/Jayapura": "WIT",
};

/**
 * 10.25 → "10,3". Round half up (away from zero) on the decimal text of the number, like
 * Python's Decimal(str(x)).quantize(..., ROUND_HALF_UP), so 1.005 → "1,01" (not "1,00").
 */
export function fmtDec(x: number, places = 1): string {
  if (!Number.isFinite(x)) throw new RangeError(`fmtDec: ${x}`);
  const negative = x < 0;
  // Shortest round-trip text (like Python's str); toFixed only for exponent notation.
  let text0 = String(Math.abs(x));
  if (/e/i.test(text0)) text0 = Math.abs(x).toFixed(20);
  const [i, f = ""] = text0.split(".");
  const digits = (i + f.padEnd(places + 1, "0")).split("").map(Number);
  const keep = i.length + places;
  let roundUp = digits[keep] >= 5;
  const kept = digits.slice(0, keep);
  for (let k = kept.length - 1; roundUp && k >= 0; k--) {
    kept[k] += 1;
    roundUp = kept[k] === 10;
    if (roundUp) kept[k] = 0;
  }
  if (roundUp) kept.unshift(1);
  const intLen = kept.length - places;
  const whole = kept.slice(0, intLen).join("").replace(/^0+(?=\d)/, "");
  const frac = kept.slice(intLen).join("");
  const text = places > 0 ? `${whole},${frac}` : whole;
  const isZero = /^[0,]+$/.test(text);
  return negative && !isZero ? `-${text}` : text;
}

/** Integer without decimals, otherwise one decimal: 37 → "37", 37.5 → "37,5". */
export function fmtNum(x: number): string {
  return Number.isInteger(x) ? String(x) : fmtDec(x, 1);
}

/** Calendar date parts of "YYYY-MM-DD" (no time zone shift). */
function parseDate(d: string): { y: number; m: number; day: number } {
  const match = /^(\d{4})-(\d{2})-(\d{2})$/.exec(d);
  if (!match) throw new RangeError(`not a YYYY-MM-DD date: ${d}`);
  return { y: Number(match[1]), m: Number(match[2]), day: Number(match[3]) };
}

/** "2026-12-16" → "16 Des 2026". */
export function fmtDate(d: string): string {
  const { y, m, day } = parseDate(d);
  return `${day} ${MONTHS[m - 1]} ${y}`;
}

/** "2026-12" → "Desember 2026". */
export function fmtMonth(period: string): string {
  const [y, m] = period.split("-").map(Number);
  return `${MONTHS_LONG[m - 1]} ${y}`;
}

/** ("2026-12-14", "2026-12-20") → "14–20 Des 2026"; across months/years like templates.py. */
export function fmtDateRange(a: string, b: string): string {
  const s = parseDate(a);
  const e = parseDate(b);
  if (s.y === e.y && s.m === e.m) return `${s.day}–${e.day} ${MONTHS[e.m - 1]} ${e.y}`;
  if (s.y === e.y) return `${s.day} ${MONTHS[s.m - 1]}–${e.day} ${MONTHS[e.m - 1]} ${e.y}`;
  return `${fmtDate(a)}–${fmtDate(b)}`;
}

function isoDate(t: number): string {
  return new Date(t).toISOString().slice(0, 10);
}

/** ISO week "2026-W51" → ["2026-12-14", "2026-12-20"] (Monday–Sunday). */
export function isoWeekBounds(week: string): [string, string] {
  const match = /^(\d{4})-W(\d{2})$/.exec(week);
  if (!match) throw new RangeError(`not an ISO week: ${week}`);
  const year = Number(match[1]);
  const w = Number(match[2]);
  const jan4 = Date.UTC(year, 0, 4);
  const jan4Dow = (new Date(jan4).getUTCDay() + 6) % 7; // Monday = 0
  const monday = jan4 - jan4Dow * 86_400_000 + (w - 1) * 7 * 86_400_000;
  return [isoDate(monday), isoDate(monday + 6 * 86_400_000)];
}

/** "2026-W51" → "14–20 Des 2026". */
export function fmtIsoWeek(week: string): string {
  const [a, b] = isoWeekBounds(week);
  return fmtDateRange(a, b);
}

function zonedParts(isoUtc: string, timeZone: string) {
  const parts = new Intl.DateTimeFormat("en-GB", {
    timeZone,
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    second: "2-digit",
    hourCycle: "h23",
  }).formatToParts(new Date(isoUtc));
  const get = (type: string) => parts.find((p) => p.type === type)!.value;
  return { date: `${get("year")}-${get("month")}-${get("day")}`, hh: get("hour"), mm: get("minute"), ss: get("second") };
}

export function tzAbbr(timeZone: string = DEFAULT_TZ): string {
  return TZ_ABBR[timeZone] ?? timeZone;
}

/** "2026-12-16T02:20:11Z" → "09.20 WIB" (time in the cooperative's zone). */
export function fmtTime(isoUtc: string, timeZone: string = DEFAULT_TZ, withSeconds = false): string {
  const { hh, mm, ss } = zonedParts(isoUtc, timeZone);
  return `${hh}.${mm}${withSeconds ? `.${ss}` : ""} ${tzAbbr(timeZone)}`;
}

/** "2026-12-16T02:20:11Z" → "09.20" (zone shown elsewhere; header "Diperbarui 09.20", D04 4.0). */
export function fmtClock(isoUtc: string, timeZone: string = DEFAULT_TZ): string {
  const { hh, mm } = zonedParts(isoUtc, timeZone);
  return `${hh}.${mm}`;
}

/** "2026-12-16T02:20:11Z" → "16 Des 2026, 09.20 WIB". */
export function fmtDateTime(isoUtc: string, timeZone: string = DEFAULT_TZ): string {
  const { date } = zonedParts(isoUtc, timeZone);
  return `${fmtDate(date)}, ${fmtTime(isoUtc, timeZone)}`;
}

/** Calendar date in the cooperative's zone: "2026-12-15T18:00:00Z" → "2026-12-16" (WIB). */
export function localDate(isoUtc: string, timeZone: string = DEFAULT_TZ): string {
  return zonedParts(isoUtc, timeZone).date;
}

export const WEEKDAYS = ["Minggu", "Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu"];

/** "2026-12-16" → "Rabu, 16 Des 2026" (a calendar date, no zone shift). */
export function fmtWeekdayDate(d: string): string {
  const { y, m, day } = parseDate(d);
  return `${WEEKDAYS[new Date(Date.UTC(y, m - 1, day)).getUTCDay()]}, ${fmtDate(d)}`;
}

/** "2026-12-16T02:12:31Z" → "Rabu, 16 Des 2026, 09.12 WIB" (alert opened, D04 L-A2). */
export function fmtWeekdayDateTime(isoUtc: string, timeZone: string = DEFAULT_TZ): string {
  const { date } = zonedParts(isoUtc, timeZone);
  const { y, m, day } = parseDate(date);
  const weekday = WEEKDAYS[new Date(Date.UTC(y, m - 1, day)).getUTCDay()];
  return `${weekday}, ${fmtDateTime(isoUtc, timeZone)}`;
}

/** The value as the system stored it, comma decimal, no rounding: 10.25 → "10,25" (D02 "angka asli"). */
export function fmtRaw(x: number): string {
  return String(x).replace(".", ",");
}

/** "2026-12-16T02:20:11Z" → "2026-12-16T09:20" for <input type="datetime-local"> in the cooperative's zone. */
export function toLocalInput(isoUtc: string, timeZone: string = DEFAULT_TZ): string {
  const { date, hh, mm } = zonedParts(isoUtc, timeZone);
  return `${date}T${hh}:${mm}`;
}

/** The reverse: wall-clock "2026-12-16T09:20" in `timeZone` → "2026-12-16T02:20:00.000Z". null if not a date. */
export function fromLocalInput(local: string, timeZone: string = DEFAULT_TZ): string | null {
  const m = /^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})$/.exec(local);
  if (!m) return null;
  const [y, mo, d, h, mi] = m.slice(1).map(Number);
  const wall = Date.UTC(y, mo - 1, d, h, mi);
  if (Number.isNaN(wall)) return null;
  // The zone's offset at that moment, found by reading the guess back in the zone (twice, for DST edges).
  let guess = wall;
  for (let i = 0; i < 2; i++) {
    const p = zonedParts(new Date(guess).toISOString(), timeZone);
    const [py, pmo, pd] = p.date.split("-").map(Number);
    const shown = Date.UTC(py, pmo - 1, pd, Number(p.hh), Number(p.mm));
    guess += wall - shown;
  }
  return new Date(guess).toISOString();
}
