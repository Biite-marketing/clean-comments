// catalog00 helpers
// ---------------------------------------------

// add up the values
export function total_catalog00(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_catalog00(items) { return items.length; }

export function label_catalog00(item) {
  return `catalog00:` + item.id; // build the label
}
