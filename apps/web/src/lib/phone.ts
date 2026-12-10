/**
 * Phone number as typed on a cheap phone → E.164 for `login` (LoginRequest.phone_e164).
 * "0812-0000-0002", "62812 0000 0002" and "+6281200000002" all become "+6281200000002".
 * Anything else is passed through trimmed, so the API decides (422 / 401).
 */
export function toE164(input: string): string {
  const compact = input.replace(/[\s\-().]/g, "");
  if (/^\+\d+$/.test(compact)) return compact;
  if (/^0\d+$/.test(compact)) return "+62" + compact.slice(1);
  if (/^62\d+$/.test(compact)) return "+" + compact;
  return input.trim();
}
