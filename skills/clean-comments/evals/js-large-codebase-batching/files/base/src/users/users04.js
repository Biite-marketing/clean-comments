// users04 helpers
// ---------------------------------------------

// add up the values
export function total_users04(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_users04(items) { return items.length; }

export function label_users04(item) {
  return `users04:` + item.id; // build the label
}
