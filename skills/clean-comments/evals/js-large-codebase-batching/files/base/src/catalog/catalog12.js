// catalog12 helpers
// ---------------------------------------------

// add up the values
export function total_catalog12(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_catalog12(items) { return items.length; }

export function label_catalog12(item) {
  return `catalog12:` + item.id; // build the label
}
