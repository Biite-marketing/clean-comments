// users09 helpers
// ---------------------------------------------

// add up the values
export function total_users09(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_users09(items) { return items.length; }

export function label_users09(item) {
  return `users09:` + item.id; // build the label
}
