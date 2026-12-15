// users13 helpers
// ---------------------------------------------

// add up the values
export function total_users13(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_users13(items) { return items.length; }

export function label_users13(item) {
  return `users13:` + item.id; // build the label
}
