// catalog03 helpers
// ---------------------------------------------

// add up the values
export function total_catalog03(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_catalog03(items) { return items.length; }

export function label_catalog03(item) {
  return `catalog03:` + item.id; // build the label
}
