// Numbers, dates and phone numbers, always the same way. Times are Indian times, also on a computer elsewhere.
const NUMBER = new Intl.NumberFormat("en-IN");
const MONEY = new Intl.NumberFormat("en-IN", { style: "currency", currency: "INR" });
const INDIA = { timeZone: "Asia/Kolkata", day: "numeric", month: "short", year: "numeric" } as const;
const DAY = new Intl.DateTimeFormat("en-GB", INDIA);
const TIME = new Intl.DateTimeFormat("en-GB", { ...INDIA, hour: "2-digit", minute: "2-digit" });

export const showNumber = (value: number) => NUMBER.format(value);
export const showMoney = (value: string | number | null) => (value === null ? "" : MONEY.format(Number(value)));
export const showDay = (value: string | null) => (value ? DAY.format(new Date(value)) : "");
export const showTime = (value: string | null) => (value ? TIME.format(new Date(value)) : "");
/** 919876543210 is easier to read as 91 98765 43210. */
export const showPhone = (phone: string) => phone.replace(/^(91)(\d{5})(\d{5})$/, "$1 $2 $3");

/** A moment as the value of a date and time field, in Indian time. */
export const toTimeField = (moment: Date) => new Date(moment.getTime() + 5.5 * 3_600_000).toISOString().slice(0, 16);
export const fromTimeField = (value: string) => `${value}:00+05:30`;
