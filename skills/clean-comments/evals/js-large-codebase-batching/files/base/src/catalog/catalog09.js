// catalog09 helpers
// ---------------------------------------------

// add up the values
export function total_catalog09(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_catalog09(items) { return items.length; }

export function label_catalog09(item) {
  return `catalog09:` + item.id; // build the label
}
