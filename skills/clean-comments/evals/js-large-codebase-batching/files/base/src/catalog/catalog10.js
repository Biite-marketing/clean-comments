// catalog10 helpers
// ---------------------------------------------

// add up the values
export function total_catalog10(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_catalog10(items) { return items.length; }

export function label_catalog10(item) {
  return `catalog10:` + item.id; // build the label
}
