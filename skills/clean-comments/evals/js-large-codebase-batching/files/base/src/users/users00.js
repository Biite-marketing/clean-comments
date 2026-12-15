// users00 helpers
// ---------------------------------------------

// add up the values
export function total_users00(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_users00(items) { return items.length; }

export function label_users00(item) {
  return `users00:` + item.id; // build the label
}
