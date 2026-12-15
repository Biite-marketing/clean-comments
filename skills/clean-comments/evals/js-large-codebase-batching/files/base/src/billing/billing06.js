// billing06 helpers
// ---------------------------------------------

// add up the values
export function total_billing06(items) {
  let sum = 0;
  for (const x of items) { // loop over items
    sum += x.value;
  }
  return sum; // return the result
}

// old version:
// export function total_billing06(items) { return items.length; }

export function label_billing06(item) {
  return `billing06:` + item.id; // build the label
}
