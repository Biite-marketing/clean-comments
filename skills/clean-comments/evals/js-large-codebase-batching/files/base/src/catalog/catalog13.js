// catalog13 helpers
// ---------------------------------------------

// add up the values
export function total_catalog13(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_catalog13(items) { return items.length; }

export function label_catalog13(item) {
  return `catalog13:` + item.id; // build the label
}
