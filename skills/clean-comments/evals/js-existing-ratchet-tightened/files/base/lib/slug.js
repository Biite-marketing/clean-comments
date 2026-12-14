// slugify a string
export function slugify(s) {
  // lowercase it
  return s
    .toLowerCase()
    .normalize("NFKD") // split accents from letters
    .replace(/[\u0300-\u036f]/g, "") // drop the accents
    .replace(/[^a-z0-9]+/g, "-") // non-alphanumerics become dashes
    .replace(/^-|-$/g, "");
}

// prettier-ignore
export const RESERVED = [
  "admin", "api",
  "login", "logout",
];

// TODO(maria): switch to the new slug service once it ships (shipped and removed in 2024, see #88)
export function isReserved(slug) {
  return RESERVED.includes(slug); // check reserved
}
