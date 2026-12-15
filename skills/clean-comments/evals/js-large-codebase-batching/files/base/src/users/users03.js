// users03 helpers
// ---------------------------------------------

// add up the values
export function total_users03(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_users03(items) { return items.length; }

export function label_users03(item) {
  return `users03:` + item.id; // build the label
}
