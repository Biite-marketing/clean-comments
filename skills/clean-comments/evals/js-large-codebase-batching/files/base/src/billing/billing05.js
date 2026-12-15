// billing05 helpers
// ---------------------------------------------

// add up the values
export function total_billing05(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_billing05(items) { return items.length; }

export function label_billing05(item) {
  return `billing05:` + item.id; // build the label
}
