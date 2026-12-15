// leftpad, vendored from npm (MIT)
// pad a string on the left
export function leftpad(s, n, c = " ") {
  // loop until long enough
  while (s.length < n) s = c + s;
  return s;
}
