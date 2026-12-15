// users10 helpers
// ---------------------------------------------

// add up the values
export function total_users10(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_users10(items) { return items.length; }

export function label_users10(item) {
  return `users10:` + item.id; // build the label
}
