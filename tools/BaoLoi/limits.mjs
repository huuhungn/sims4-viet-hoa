// Kept out of worker.mjs: the Workers runtime accepts only handlers as exports of the entry file.

// Longest text per field, in UTF-16 units like the maxlength attribute.
export const LIMITS = { seen: 1000, fix: 1000, place: 200, english: 1000, release: 100, details: 6000 };
// A Vietnamese letter takes up to 9 bytes in a form body, so every field filled to its limit still fits.
export const MAX_BODY = 96 * 1024;
export const MAX_PER_DAY = 1000;
// 10000 reports with every field full are about 280 MB; D1 stops at 500 MB on the free plan.
export const MAX_STORED = 10000;
