// catalog07 helpers
// ---------------------------------------------

// add up the values
export function total_catalog07(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_catalog07(items) { return items.length; }

export function label_catalog07(item) {
  return `catalog07:` + item.id; // build the label
}
