/** Turns raw values into text for people. */

const LOCALE = "en-GB";
const TIME_ZONE = "Asia/Dhaka";

const wholeNumber = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 0 });
const compactNumber = new Intl.NumberFormat(LOCALE, { notation: "compact", maximumFractionDigits: 1 });
const percent = new Intl.NumberFormat(LOCALE, { style: "percent", maximumFractionDigits: 0 });
const dayMonth = new Intl.DateTimeFormat(LOCALE, { day: "numeric", month: "short", timeZone: TIME_ZONE });
const dayTime = new Intl.DateTimeFormat(LOCALE, {
  day: "numeric",
  month: "short",
  hour: "2-digit",
  minute: "2-digit",
  timeZone: TIME_ZONE,
});

/** 1234.5 -> "1,235" */
export const formatNumber = (value: number): string => wholeNumber.format(value);
/** 12900 -> "12.9K". Capitals, because browsers disagree on the case of the unit. */
export const formatCompact = (value: number): string => compactNumber.format(value).toUpperCase();
/** 0.42 -> "42%" */
export const formatPercent = (value: number): string => percent.format(value);
/** "2026-12-24" -> "24 Dec" */
export const formatDay = (iso: string): string => dayMonth.format(new Date(iso));
/** Date and time in Dhaka. */
export const formatTime = (iso: string): string => dayTime.format(new Date(iso));

/** Money with its currency: "৳1,235", or "USD 12" for other currencies. */
export function formatMoney(amount: string | number, currency = "BDT"): string {
  const sign = currency === "BDT" ? "৳" : `${currency} `;
  return sign + wholeNumber.format(Number(amount));
}

/** Names whose spelling the general rule would get wrong. */
const PROPER_NAMES: Record<string, string> = { whatsapp: "WhatsApp", woocommerce: "WooCommerce" };

/** "unknown_product" -> "Unknown product" */
export function toLabel(code: string): string {
  if (PROPER_NAMES[code]) return PROPER_NAMES[code];
  const words = code.replaceAll("_", " ");
  return words.charAt(0).toUpperCase() + words.slice(1);
}

/** "1 order", "2 orders" */
export function countOf(count: number, noun: string): string {
  return `${formatNumber(count)} ${noun}${count === 1 ? "" : "s"}`;
}
